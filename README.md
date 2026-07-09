# md2pdf / md2tex

MarkdownファイルからPDFを1コマンドで生成するツールセット。
技術書の執筆を「Markdownで書き・<idx>LuaLaTeX</idx>LuaLaTeXで組版する」ワークフローのために設計した。

- **md2pdf** — メインコマンド。MDファイルを受け取り、PDFを出力する
- **md2tex** — md2pdfが内部で使うMarkdown→LaTeX変換スクリプト。単体でも使える

> 綺麗な本を組版したいなら、`main.tex` と `body.tex` を参照して、
> あとはMarkdownファイルだけに集中して書けば、O'Reilly風の本ができます。

---

## 設計の考え方

### なぜPandocを使わないか

Pandoc<idx>Pandoc</idx>は汎用性のために多数のマクロを自動挿入する。変換結果のTeXファイルは複雑になり、
後から手で修正しにくい。md2tex は「使った記法だけを変換する」という方針で、
出力がシンプルで読みやすい。

問題が起きたときも、500行のスクリプトであれば自分で追える。

### ファイル構成の考え方

書籍プロジェクトでは `main.tex` + `Makefile` で管理する：

```
project/
├── main.tex      # プリアンブルのみ。一度作ったら触らない
├── body.tex      # \begin{document} 〜 \end{document}。章の追加はここだけ
├── ch1.md        # Markdownで執筆
├── ch1.tex       # md2texが自動生成。手で触らない
└── images/       # Mermaidダイアグラムの出力先
```

`main.tex` はプリアンブルの設定ファイルとして安定させ、
章の追加・順序変更は `body.tex` だけで完結する。

単発でチャプターや資料をPDF化するときは `md2pdf` を使う。

---

## インストール

<idx>Python</idx> Python ３.10以上が必要。追加パッケージは不要（標準ライブラリのみ）。

まずこのリポジトリをクローンする。以降、想定する使い方は3ケース。

```sh
git clone <このリポジトリのURL> ~/src/md2tex
```

`md2pdf` はコマンドがシンボリックリンクでも**リンクを辿って本体の場所を解決**し、
その隣にある `md2tex.py` / `fonts/` / `main.tex` を自動で参照する。
そのためリンクを張るだけで動き、フォントやスタイルを別途コピーする必要はない。

> [!NOTE]
> `fonts` と `main.tex` はリポジトリ同梱のシンボリックリンク
> （それぞれ `oreilly_style_fonts/`・`oreilly_style_main_B5.tex` を指す）。
> クローンすればそのまま解決される。

### Windows の場合（WSL）

Windows では <idx>WSL</idx>WSL2 上の Linux（Ubuntu 等）で動かす。
フォントは同梱なので、Linux 版 TeX を入れればそのまま使える。

1. WSL2 と Ubuntu を導入する（PowerShell を管理者で）。

   ```powershell
   wsl --install
   ```

2. Ubuntu を開き、TeX と Python・git を入れる。日本語 <idx>LuaLaTeX</idx>LuaLaTeX
   （`luatexja`）と `upmendex` が必要。確実なのは全部入りの `texlive-full`：

   ```sh
   sudo apt update
   sudo apt install -y texlive-full python3 git make
   # 最小構成でよければ texlive-full の代わりに:
   # sudo apt install -y texlive-luatex texlive-lang-japanese texlive-latex-extra latexmk python3 git make
   ```

   > [!NOTE]
   > `make` は Ubuntu に既定で入っていないので明示的に入れる（ケース3で使う）。

3. **WSL の Linux 側（`~/…`）にクローンする。** `/mnt/c/…`（Windows ドライブ）は
   避ける — シンボリックリンク（`fonts`・`main.tex`）が壊れやすく、改行コードの
   事故も起きる。

   ```sh
   git clone <このリポジトリのURL> ~/src/md2tex
   ```

4. あとは Linux と同じ。下の**ケース1〜3**の手順をそのまま WSL 内で実行する。

> [!NOTE]
> このリポジトリは `.gitattributes` で `.sh` / `.py` / `Makefile` を必ず LF で
> 取り出すよう指定している。Windows の git（`core.autocrlf=true`）でクローンしても
> スクリプトが CRLF 化せず、WSL の bash で `bad interpreter: ...^M` にならない。
> macOS・Linux はもともと LF なので影響はない。

> [!TIP]
> エディタは Windows 側の VS Code から「WSL」拡張で開くと、Linux 側のファイルを
> そのまま編集できる。

### ケース1: 個人利用（`~/bin` にリンク・おすすめ）

`~/bin`（PATHの通ったディレクトリ）に `md2pdf` / `md2tex` のリンクを2本張る。
`git pull` すれば更新も自動で反映される。

```sh
ln -s ~/src/md2tex/md2pdf.sh ~/bin/md2pdf
ln -s ~/src/md2tex/md2tex.py ~/bin/md2tex
```

### ケース2: システムワイド導入（`install.sh`）

複数ユーザーで共有する場合は、同梱の `install.sh` で
本体を `/usr/local/lib/md2tex`（既定）へコピーし、`/usr/local/bin` に
コマンドのリンクを張る。

```sh
cd ~/src/md2tex
sudo ./install.sh                     # /usr/local に導入
sudo PREFIX=/opt/md2tex ./install.sh  # 導入先を変えたいとき（例: /opt）
sudo ./install.sh uninstall           # 削除
```

導入先の `bin/` が PATH に含まれていることを確認する。

### ケース3: 書籍プロジェクトで使う（`main.tex` + `Makefile`）

複数章をまとめて1冊のPDFにする場合は、プロジェクトディレクトリに
スタイルとフォントのリンクを張り、`Makefile` と `body.tex` を持ち込む。

```sh
cd ~/mybook
ln -s ~/src/md2tex/main.tex .    # 共有スタイル（プリアンブル）
ln -s ~/src/md2tex/fonts  .      # フォント一式
cp   ~/src/md2tex/Makefile .     # そのまま使う
cp   ~/src/md2tex/body.tex .     # 章構成に合わせて編集する
```

`body.tex` を開き、章の `\include{}` を自分の構成に合わせて書き換える。
あとは `make` で全 `.md` を変換してPDFを生成する（詳細は後述の
「Makefileとの組み合わせ」を参照）。

---

<idx>Mermaid</idx> Mermaidダイアグラムを使う場合は、いずれのケースでも `mmdc` を追加インストールする：

```sh
sudo apt install -y nodejs npm
sudo npm install -g @mermaid-js/mermaid-cli
```

> [!NOTE]
> snap 版（`snap install mermaid-cli`）は避ける。コマンド名が `mmdc` にならず、
> サンドボックスで `md2pdf` の一時ディレクトリにアクセスできないため動かない。
> 上記の npm 版を使うこと。

> [!NOTE]
> WSL/Linux では `mmdc` が内部で使う Chromium の依存ライブラリが必要な場合がある
> （不足すると図の生成に失敗する）。その場合は次を入れる：
> `sudo apt install -y libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libgbm1 libasound2`。
> なお `mmdc` が無い・失敗した場合はコードブロックにフォールバックし、PDF 生成自体は続行する。

---

## md2pdf の使い方

MDファイルを渡すだけでPDFを生成する。`main.tex` は不要。

```sh
md2pdf chapter1.md        # -> chapter1.pdf（同じディレクトリに出力）
```

内部では以下の処理を自動実行する：

1. `md2tex.py` で `.md` → `.tex` に変換（本文を `content.tex` に出力）
2. スクリプト本体の隣にある共有スタイル `main.tex`（B5判・オライリースタイル）を使う
3. <idx>LuaLaTeX</idx> LuaLaTeX でコンパイル（<idx>索引</idx> 索引があれば upmendex → 再コンパイル）
4. 生成した PDF を元の `.md` と同じディレクトリに保存

> [!NOTE]
> `md2pdf` はスクリプト本体と同じ場所の `fonts/` と `main.tex` を参照する。
> `~/bin` にシンボリックリンクを張って呼び出した場合もリンクを辿って解決する。

---

## md2tex の使い方

`md2tex` 単体でも使える。書籍プロジェクトで `Makefile` と組み合わせる場合に使う。

```sh
# 1ファイルを変換（chapter1.md -> chapter1.tex）
md2tex chapter1.md

# 出力ファイル名を指定
md2tex chapter1.md -o out.tex

# 複数ファイルを一括変換
md2tex *.md

# # をセクションとして変換（節単位のファイルの場合）
md2tex --top-level section ch1sec1.md
```

### `--top-level` オプション

| 指定 | `#` の変換先 | `##` の変換先 | 用途 |
|---|---|---|---|
| `chapter`（デフォルト） | `\chapter` | `\section` | 章単位のMDファイル |
| `section` | `\section` | `\subsection` | 節単位のMDファイル |

---

## Makefileとの組み合わせ（書籍プロジェクト）

<idx>Makefile</idx>Makefileと組み合わせることで、`make` 1コマンドでMDの変換からPDF生成まで一括実行できる。

```make
MD_FILES := $(shell find . -name "*.md")
TEX_FILES := $(MD_FILES:.md=.tex)

all: $(TEX_FILES)
	lualatex main.tex
	upmendex main.idx
	lualatex main.tex

%.tex: %.md
	md2tex $< -o $@

clean:
	rm -f $(TEX_FILES)
	find . -name "*.aux" -delete
	find . -name "*.log" -delete
	find . -name "*.toc" -delete
	find . -name "*.idx" -delete
	find . -name "*.ind" -delete
```

---

## サポートしているMarkdown記法

### 見出し

```markdown
# 章タイトル        -> \chapter{} または \section{}（--top-levelによる）
## セクション       -> \section{} または \subsection{}
### サブセクション  -> \subsection{} または \subsubsection{}
```

### 文字装飾

```markdown
**太字**            -> \textbf{太字}
*斜体*              -> \textit{斜体}
`インラインコード`  -> \texttt{インラインコード}
```

`\texttt{}` 内のバックスラッシュ・アンダースコアなどは自動でエスケープされる。

```markdown
`\r\n` -> \texttt{\textbackslash{}r\textbackslash{}n}
`a_b`  -> \texttt{a\_b}
```

### リンクと画像

```markdown
[ラベル](https://example.com)  -> \href{https://example.com}{ラベル}
![キャプション](image.png)     -> \begin{figure}...\includegraphics...
```

### コードブロック

言語を指定すると<idx>listings</idx>listingsパッケージでシンタックスハイライトが有効になる。

```sh
git switch -c feature/new-chapter
git add ch3.md
git commit -m "ch3: ブランチの説明を追加"
```

```python
def greet(name):
    print(f"Hello, {name}!")
```

listingsパッケージが対応していない言語（`markdown`, `yaml`, `json` など）は
言語指定なしで出力する（エラーにならない）。

### Mermaidダイアグラム

`mmdc` がインストールされていれば、PNGに変換して `\includegraphics` で埋め込む。
`mmdc` がない場合はコードブロックとしてフォールバックする。

```mermaid
graph LR
    A[Working Tree] -->|git add| B[Staging Area]
    B -->|git commit| C[Local Repository]
    C -->|git checkout| A
```

生成されたPNGは `images/` フォルダに保存される（`--scale 3` で高解像度出力）。
PDF変換ではなくPNG直接出力のため、図が複数ページにわたる問題が発生しない。

#### 図の幅指定（%%width）

コードブロックの先頭に `%%width=XX%` を書くと、LaTeX上での表示幅を指定できる。
`%%` はMermaidのコメント記法なので、図の描画には影響しない。

```mermaid
%%width=60%
graph LR
    A --> B --> C
```

| 指定 | LaTeX上の幅 | 用途 |
|---|---|---|
| 省略 | `0.8\linewidth`（デフォルト） | 通常の図 |
| `%%width=100%` | `1.0\linewidth` | 横幅いっぱいに広げたい図 |
| `%%width=50%` | `0.5\linewidth` | 小さめの図・2列レイアウトなど |

> [!NOTE]
> `%%width=XX%` は必ずコードブロックの**1行目**に書く。2行目以降は認識されない。

### リスト

<idx>箇条書き</idx>箇条書き・<idx>番号付きリスト</idx>番号付きリスト・混在ネストに対応する。

**箇条書き（itemize）**

- アイテムA
- アイテムB
  - ネストされたアイテム
- アイテムC

**番号付きリスト（enumerate）**

1. 最初のステップ
2. 次のステップ
3. 最後のステップ

**混在ネスト**

1. `main.tex` と `body.tex` をプロジェクトにコピーする
2. `body.tex` に章の `\include{}` を追加する
3. `make` を実行する
   - Makefile が `md2tex` を呼び出して `.md` → `.tex` を変換する
   - LuaLaTeX が `main.pdf` を生成する

> [!NOTE]
> インデントは2スペースまたは3スペースどちらでもネストと認識される。

### テーブル

アライメント（左寄せ・中央・右寄せ）に対応。ページ幅を超える場合は自動縮小する。

| 記法 | 変換先 | 備考 |
|---|---|---|
| `**太字**` | `\textbf{}` | インライン |
| `` `code` `` | `\texttt{}` | 特殊文字自動エスケープ |
| `> [!NOTE]` | `\begin{note}` | GitHub Alert記法 |

### NOTE / TIP / WARNING

<idx>GitHub Alert</idx>GitHub Alert記法をそのまま使える。

> [!NOTE]
> これは補足情報や注記を書く欄です。

> [!TIP]
> 読者の作業を効率化するヒントや、覚えておくと便利な知識を書く欄です。

> [!WARNING]
> データの損失や取り返しのつかない操作など、特に注意が必要な内容を書く欄です。

### 索引エントリ

`<idx>タグ</idx>` は通常テキスト中・行単独どちらでも使える。
コードブロック内では処理されない（仕様）。

```markdown
Gitは分散型の<idx>バージョン管理システム</idx>です。
```

`main.tex` に `\usepackage{makeidx}` と `\makeindex` を追加し、
`body.tex` の末尾に `\printindex` を置く。ビルドは：

```sh
lualatex main.tex
upmendex main.idx   # 日本語対応の索引ソート
lualatex main.tex
```

### 引用ブロック

```markdown
> 通常の引用はquote環境になる。
```

### 水平線

```markdown
---
```

`\medskip`（縦方向の余白）に変換される。章・節の間の区切りとして使う。

---

## 既知の制限

- コードブロック内の `<idx>` タグは処理されない（通常テキスト中にのみ使う）
- 表の中でのMarkdown記法（太字・リンクなど）は基本的に動作するが、複雑なネストは未対応
- コードブロック内のバッククォートのエスケープは未対応
- Mermaidの `gitGraph` は mmdc v10以降が必要

---

## 動作環境

- <idx>Python</idx> Python ３.10以上
- <idx>TeXLive</idx> MacTeX 2023以上（LuaLaTeX / upmendex）。Linux も可、Windows は WSL2 経由
- mmdc（<idx>Mermaid CLI</idx>Mermaid CLI）— オプション
- `oreilly_style_fonts/` — フォント一式（リポジトリ同梱。`fonts/` から自動参照される）
