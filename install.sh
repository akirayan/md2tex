#!/bin/bash
# md2pdf / md2tex をシステムワイドにインストールする。
#
# 使い方（クローンしたディレクトリ内で）:
#   sudo ./install.sh              # /usr/local に導入
#   sudo PREFIX=/opt/md2tex ./install.sh   # 任意の場所に導入
#   sudo ./install.sh uninstall    # 削除
#
# 本体一式を $PREFIX/lib/md2tex にコピーし、$PREFIX/bin に
# md2pdf / md2tex のシンボリックリンクを張る。md2pdf はリンクを辿って
# 本体の場所を解決するので、隣接する md2tex.py / fonts/ / main.tex を
# 正しく参照できる。

set -e

PREFIX="${PREFIX:-/usr/local}"
LIBDIR="$PREFIX/lib/md2tex"
BINDIR="$PREFIX/bin"

# このスクリプト自身のあるディレクトリ（＝クローンしたリポジトリ）
SRC="$(cd -P "$(dirname "$0")" && pwd)"

if [ "${1:-}" = "uninstall" ]; then
    rm -f "$BINDIR/md2pdf" "$BINDIR/md2tex"
    rm -rf "$LIBDIR"
    echo "Uninstalled: removed $LIBDIR and links in $BINDIR"
    exit 0
fi

mkdir -p "$LIBDIR" "$BINDIR"

# 本体・スタイル・テンプレートをコピー
cp "$SRC/md2pdf.sh"                "$LIBDIR/md2pdf.sh"
cp "$SRC/md2tex.py"                "$LIBDIR/md2tex.py"
cp "$SRC/oreilly_style_main_B5.tex" "$LIBDIR/oreilly_style_main_B5.tex"
cp "$SRC/body.tex"                 "$LIBDIR/body.tex"

# フォントはシンボリックリンクの実体をたどってコピー（-L）
rm -rf "$LIBDIR/oreilly_style_fonts"
cp -RL "$SRC/oreilly_style_fonts"  "$LIBDIR/oreilly_style_fonts"

# main.tex / fonts の相対リンクを張り直す（md2pdf はこの2つを参照する）
ln -sfn oreilly_style_main_B5.tex  "$LIBDIR/main.tex"
ln -sfn oreilly_style_fonts        "$LIBDIR/fonts"

chmod +x "$LIBDIR/md2pdf.sh" "$LIBDIR/md2tex.py"

# コマンドのリンクを $PREFIX/bin に張る
ln -sfn "$LIBDIR/md2pdf.sh" "$BINDIR/md2pdf"
ln -sfn "$LIBDIR/md2tex.py" "$BINDIR/md2tex"

echo "Installed:"
echo "  files    -> $LIBDIR"
echo "  commands -> $BINDIR/md2pdf, $BINDIR/md2tex"
echo
echo "$BINDIR が PATH に含まれていることを確認してください。"
