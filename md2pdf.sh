#!/bin/bash
# convert markdown file to pdf file, no frontmatter and no backmatter
# Usage: md2pdf filename.md
# 依存（スクリプト本体と同じ場所）:
#   - md2tex.py  … Markdown -> LaTeX 変換スクリプト
#   - fonts/     … フォント一式（シンボリックリンク可）
#   - main.tex   … 共有スタイル oreilly_style_main_B5.tex へのリンク（プリアンブル）
# main.tex はリンクなので、スタイル／フォントの変更が自動で反映される。
# これらはスクリプト「本体」の隣を参照するため、~/bin などに md2pdf の
# シンボリックリンクを張って PATH から呼び出しても正しく解決される。

set -e

if [ $# -ne 1 ]; then
    echo "Usage: $0 <filename.md>" >&2
    exit 1
fi

MD_FILE="$1"
[ -f "$MD_FILE" ] || { echo "Error: file not found: $MD_FILE" >&2; exit 1; }

MD_ABS="$(cd "$(dirname "$MD_FILE")" && pwd)/$(basename "$MD_FILE")"
MD_DIR=$(dirname "$MD_ABS")
MD_BASE=$(basename "$MD_ABS" .md)

# スクリプト「本体」のディレクトリを求める。$0 が ~/bin/md2pdf のような
# シンボリックリンクでも、リンクを辿ってリポジトリ内の実体まで解決する。
# こうすることで隣接する md2tex.py / fonts/ / main.tex を確実に見つけられ、
# 利用者は ~/bin に md2pdf・md2tex のリンクを張るだけで済む。
SOURCE="$0"
while [ -h "$SOURCE" ]; do
    DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"
    SOURCE="$(readlink "$SOURCE")"
    [ "${SOURCE#/}" = "$SOURCE" ] && SOURCE="$DIR/$SOURCE"
done
SCRIPT_DIR="$(cd -P "$(dirname "$SOURCE")" && pwd)"
MD2TEX="$SCRIPT_DIR/md2tex.py"
FONTS_ABS="$SCRIPT_DIR/fonts"
MAIN_ABS="$SCRIPT_DIR/main.tex"

[ -e "$MD2TEX" ] || { echo "Error: md2tex.py not found next to script: $MD2TEX" >&2; exit 1; }

[ -e "$MAIN_ABS" ] || { echo "Error: main.tex not found next to script: $MAIN_ABS" >&2; exit 1; }

WORK=$(mktemp -d /tmp/md2pdf.XXXXXX)
trap 'rm -rf "$WORK"' EXIT

# fonts/ をシンリンク（lualatex が ./fonts/ を解決できるように）
ln -s "$FONTS_ABS" "$WORK/fonts"

# images/ を作業ディレクトリ側に用意する。
# md2tex は mermaid の PNG を「カレントディレクトリの images/」に生成するため、
# 変換は $WORK 内で実行し、生成物が必ず $WORK/images に入るようにする（下の 1) 参照）。
# ユーザーが用意した既存画像（![](images/foo.png) 参照）があればコピーで取り込む。
#
# 旧実装は変換前に $MD_DIR/images の有無で symlink / 空dir を決めていたため、
# images/ を持たない新規 MD の初回実行では mermaid PNG が（カレント＝$MD_DIR 側の）
# images/ に出力される一方 $WORK/images は空のままとなり、lualatex が
# images/xxx.png を見つけられず失敗していた（2 回目は $MD_DIR/images が
# 存在するので symlink が張られ成功する、という「初回だけ失敗」の原因）。
mkdir "$WORK/images"
if [ -d "$MD_DIR/images" ]; then
  cp -R "$MD_DIR/images/." "$WORK/images/"
fi

# 1) md → tex 変換（本文は content.tex に出力）。
#    md2tex は mermaid PNG をカレントの images/ に書くので、$WORK 内で実行する。
( cd "$WORK" && python3 "$MD2TEX" "$MD_ABS" -o "$WORK/content.tex" )

# 2) main.tex は共有スタイル（= oreilly_style_main_B5.tex へのリンク）をそのまま使う。
#    インラインでプリアンブルをコピーしていた旧方式を廃止し、フォント等の
#    スタイル変更が常に反映されるようにする。main.tex 末尾の \include{body} が
#    下で生成する body.tex を読み込む。
ln -s "$MAIN_ABS" "$WORK/main.tex"

# 3) body.tex を生成。単一 MD 用（frontmatter / backmatter なし）。
#    共有スタイルには無い md2tex/Pandoc 由来コマンドだけ補完し、あとは
#    生成された content.tex を読み込むだけ。
cat > "$WORK/body.tex" << 'BODY'
% md2pdf 一時 body.tex — 単一 MD ドキュメント（frontmatter / backmatter なし）
% md2tex / Pandoc 由来のコマンド（共有スタイル側は未定義のため保険で補完）
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\providecommand{\passthrough}[1]{{\ttfamily\small #1}}

\begin{document}
\mainmatter
\setcounter{secnumdepth}{-1}   % 単一ドキュメントなので章番号を振らない
\include{content}              % ← md2tex が生成した本文
\printindex
\end{document}
BODY

# 4) lualatex でコンパイル（インデックスがあれば2回）
cd "$WORK"
lualatex main.tex
if [ -s main.idx ]; then
    upmendex main.idx
    lualatex main.tex
fi

# 5) 出力 PDF を元 md と同じディレクトリにコピー
cp "$WORK/main.pdf" "$MD_DIR/${MD_BASE}.pdf"
