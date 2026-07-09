#!/usr/bin/env python3
"""
md2tex.py  -  Markdown -> LaTeX 変換スクリプト（章ファイル専用）

main.tex 側で documentclass / begin{document} などを管理し、
各章は include{chapter1} のように読み込む前提。
このスクリプトは本文変換のみを担当する。

使い方:
    python3 md2tex.py chapter1.md            # -> chapter1.tex
    python3 md2tex.py chapter1.md -o out.tex # -> 出力ファイル名を指定
    python3 md2tex.py *.md                   # -> 複数ファイルを一括変換
"""

import os
import re
import subprocess
import argparse
from pathlib import Path



# listings パッケージがサポートする言語のホワイトリスト
# リストにない言語（markdown, yaml, json, toml, dockerfile など）は
# language= を省略して lstlisting のデフォルト表示にフォールバックする
_LISTINGS_LANGS = {
    "bash", "sh", "csh", "ksh",
    "c", "c++", "objective-c",
    "groovy", "kotlin",
    "r",
    "ml", "caml",
    "pascal", "delphi", "ada",
    "fortran", "cobol",
    "lisp", "prolog",
    "make", "awk",
    "vhdl", "verilog",
    "assembler",
}


# listings の言語エイリアス（MDでよく使う表記 -> listings の正式な指定）
# listings は言語名が大文字小文字を区別するため、Markdown の慣習的な小文字表記を正規化する
_LANG_ALIAS = {
    "latex":      "TeX",
    "tex":        "TeX",
    "javascript": "JavaScript",
    "html":       "HTML",
    "xml":        "XML",
    "sql":        "SQL",
    "php":        "PHP",
    "python":     "Python",
    "ruby":       "Ruby",
    "java":       "Java",
    "scala":      "Scala",
    "haskell":    "Haskell",
    "perl":       "Perl",
    "matlab":     "Matlab",
    "octave":     "Octave",
}

# 見出しレベルのマッピング（--top-level で切り替え）
HEADINGS = {
    "chapter": {
        1: r"\chapter",
        2: r"\section",
        3: r"\subsection",
        4: r"\subsubsection",
        5: r"\paragraph",
    },
    "section": {
        1: r"\section",
        2: r"\subsection",
        3: r"\subsubsection",
        4: r"\paragraph",
        5: r"\subparagraph",
    },
}

# \texttt{} 内でエスケープが必要な文字（文字 -> LaTeX表現）
_TEXTTT_ESCAPE = {
    '\\': r'\textbackslash{}',
    '{' : r'\{',
    '}' : r'\}',
    '_' : r'\_',
    '^' : r'\^{}',
    '~' : r'\textasciitilde{}',
    '$' : r'\$',
    '#' : r'\#',
    '%' : r'\%',
    '&' : r'\&',
}

# href{}{label} の表示テキスト内でエスケープが必要な文字
_LABEL_ESCAPE = {
    '_' : r'\_',
    '#' : r'\#',
    '%' : r'\%',
    '&' : r'\&',
    '$' : r'\$',
    '~' : r'\textasciitilde{}',
    '^' : r'\^{}',
}


def _parse_image_width(attrs: str) -> str:
    """{ width=90% } などの属性文字列から LaTeX の width 指定を返す。
    パーセント指定は \\linewidth の係数に変換する。未指定は 0.8\\linewidth。"""
    m = re.search(r"width\s*=\s*(\d+(?:\.\d+)?)(%?)", attrs)
    if not m:
        return r"0.8\linewidth"
    val = float(m.group(1))
    if m.group(2) == "%":
        return f"{val / 100:.2f}\\linewidth"
    return f"{m.group(1)}"


def escape_texttt(code: str) -> str:
    """texttt{} 内の特殊文字を1文字ずつエスケープする。
    str.replace() の連鎖では自分が追加した {} まで再エスケープしてしまうため、
    文字単位で処理する。
    """
    return "".join(_TEXTTT_ESCAPE.get(ch, ch) for ch in code)


def escape_label(text: str) -> str:
    """href{}{label} の表示テキスト内の特殊文字をエスケープする。
    ラベルは convert_inline 内でインラインコード等が先に \\texttt{} へ変換済みの
    ことがあるため、既にエスケープ済み（直前が \\）の文字は二重エスケープしない
    （\\texttt{} のブレースや \\_ はそのまま保持する）。"""
    text = re.sub(r'(?<!\\)&', r'\\&', text)
    text = re.sub(r'(?<!\\)#', r'\\#', text)
    text = re.sub(r'(?<!\\)_', r'\\_', text)
    text = re.sub(r'(?<!\\)%', r'\\%', text)
    text = re.sub(r'(?<!\\)\$', r'\\$', text)
    text = re.sub(r'(?<!\\)~', r'\\textasciitilde{}', text)
    text = re.sub(r'(?<!\\)\^', r'\\^{}', text)
    return text


def convert_inline(text: str) -> str:
    """インライン要素の変換（太字・斜体・インラインコード・リンク）"""
    # インラインコード `code` -> \texttt{code}
    text = re.sub(
        r"`([^`]+)`",
        lambda m: r"\texttt{" + escape_texttt(m.group(1)) + "}",
        text
    )
    # 太字 **text** -> \textbf{text}
    text = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", text)
    # 斜体 *text* -> \textit{text}
    text = re.sub(r"\*(.+?)\*", r"\\textit{\1}", text)
    # リンク [label](url) -> \href{url}{label}
    # label 側の _ などをエスケープ、url 側はそのまま
    text = re.sub(
        r"\[(.+?)\]\((.+?)\)",
        lambda m: r"\href{" + m.group(2) + "}{" + escape_label(m.group(1)) + "}",
        text
    )
    # 通常テキスト中の特殊文字をエスケープ
    text = re.sub(r'(?<!\\)&', r'\\&', text)
    text = re.sub(r'(?<!\\)#', r'\\#', text)
    text = re.sub(r'(?<!\\)_', r'\\_', text)
    text = re.sub(r'(?<!\\)%', r'\\%', text)
    text = re.sub(r'(?<!\\)\$', r'\\$', text)
    return text


def parse_table_alignment(separator_row: str) -> list[str]:
    """テーブルのセパレータ行からアライメントを読み取る"""
    cols = [c.strip() for c in separator_row.strip().strip("|").split("|")]
    aligns = []
    for col in cols:
        if col.startswith(":") and col.endswith(":"):
            aligns.append("c")
        elif col.endswith(":"):
            aligns.append("r")
        else:
            aligns.append("l")
    return aligns


_PIPE_PH = "\x00PIPE\x00"

def _split_table_row(line: str) -> list[str]:
    """テーブル行を | で分割する。\\| はリテラルパイプとして扱う。"""
    return [c.strip().replace(_PIPE_PH, "|")
            for c in line.replace("\\|", _PIPE_PH).strip().strip("|").split("|")]

_BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)

def _render_cell(c: str) -> str:
    """セル内容を変換する。<br> があれば \\makecell[tl]{...} で複数行にする。
    上揃え(t)・左寄せ(l)にすることで、行間に横罫線が無くても複数行セルの
    1行目が同じデータ行の他セルと揃い、上の行に食い込んで見えない。
    （makecell パッケージが必要。main テンプレートで読み込み済み。）"""
    parts = _BR_RE.split(c)
    if len(parts) == 1:
        return convert_inline(c)
    inner = " \\\\ ".join(convert_inline(p.strip()) for p in parts)
    return r"\makecell[tl]{" + inner + "}"


def convert_table(lines: list[str]) -> str:
    """Markdownテーブル -> LaTeX tabular"""
    header_cols = _split_table_row(lines[0])
    aligns = parse_table_alignment(lines[1])
    col_fmt = "|" + "|".join(aligns) + "|"

    # [H] で書いた場所に強制配置（float パッケージ必須）、adjustbox で横幅を制御
    # longtable は adjustbox と非互換のため使用しない。
    # ページをまたぐ大型テーブルは topfraction/textfraction の調整で対応する。
    tex = [
        "\\begin{table}[H]",
        "  \\centering",
        "  \\small",
        "  \\adjustbox{max width=\\linewidth}{%",
        f"  \\begin{{tabular}}{{{col_fmt}}}",
        "    \\hline",
        "    " + " & ".join(f"\\textbf{{{_render_cell(c)}}}" for c in header_cols) + " \\\\ \\hline",
    ]
    for row_line in lines[2:]:
        cols = _split_table_row(row_line)
        tex.append("    " + " & ".join(_render_cell(c) for c in cols) + " \\\\")
    tex += ["    \\hline", "  \\end{tabular}", "  }% end adjustbox", "\\end{table}"]
    return "\n".join(tex)


def convert_list(lines: list[str]) -> list[str]:
    """箇条書き・番号付きリストをネスト対応で変換（混在可）

    - 番号付き（1. 2. ...）と箇条書き（- * +）の混在に対応
    - インデント深さは空白文字数 // 2 で計算
    - スタックで開いている環境を管理し、深さ・タイプの変化に応じて
      begin / end を自動的に挿入する
    """

    def parse_item(line: str):
        """行のリスト種別・深さ・コンテンツを返す。非リスト行は None を返す。"""
        m = re.match(r"^(\s*)\d+\.\s+(.+)$", line)
        if m:
            return "enumerate", len(m.group(1)) // 2, m.group(2)
        m = re.match(r"^(\s*)[*\-+]\s+(.+)$", line)
        if m:
            return "itemize", len(m.group(1)) // 2, m.group(2)
        return None, 0, ""

    tex_lines = []
    stack: list[tuple[int, str]] = []   # (depth, env_name)

    for line in lines:
        env, depth, content = parse_item(line)
        if env is None:
            continue
        content = convert_inline(content)

        # 現在の深さより深い環境を閉じる
        while stack and stack[-1][0] > depth:
            _, closed = stack.pop()
            tex_lines.append("  " * (len(stack) + 1) + f"\\end{{{closed}}}")

        # 同じ深さで環境タイプが変わった場合は閉じる
        if stack and stack[-1][0] == depth and stack[-1][1] != env:
            _, closed = stack.pop()
            tex_lines.append("  " * (len(stack) + 1) + f"\\end{{{closed}}}")

        # より深い、またはスタックが空なら新しい環境を開く
        if not stack or stack[-1][0] < depth:
            stack.append((depth, env))
            tex_lines.append("  " * len(stack) + f"\\begin{{{env}}}")

        tex_lines.append("  " * (len(stack) + 1) + f"\\item {content}")

    # 残りの環境をすべて閉じる
    while stack:
        _, closed = stack.pop()
        tex_lines.append("  " * (len(stack) + 1) + f"\\end{{{closed}}}")

    return tex_lines



def render_mermaid(code: str, output_dir: str, index: int, src_prefix: str = "") -> list[str]:
    """mermaid コードを mmdc で PNG に変換し、LaTeX の figure ブロックを返す。
    mmdc が見つからない・失敗した場合は lstlisting にフォールバックする。
    src_prefix: ソースファイル名（stem）を付けることでファイル名衝突を防ぐ。
    %%width=XX% という mermaid コメントで図の幅を指定できる（例: %%width=55%）。"""
    # %%width=XX% コメントから幅を取得（mermaid はコメントとして無視する）
    width_match = re.search(r"^%%width\s*=\s*(\d+(?:\.\d+)?)%", code, re.MULTILINE)
    fig_width = f"{float(width_match.group(1)) / 100:.2f}\\linewidth" if width_match else "0.8\\linewidth"

    os.makedirs(output_dir, exist_ok=True)
    prefix = f"{src_prefix}_" if src_prefix else ""
    img_name = f"{prefix}mermaid_{index:03d}"
    mmd_path = os.path.join(output_dir, f"{img_name}.mmd")
    png_path = os.path.join(output_dir, f"{img_name}.png")

    with open(mmd_path, "w", encoding="utf-8") as f:
        f.write(code)

    try:
        subprocess.run(
            ["mmdc", "-i", mmd_path, "-o", png_path, "--scale", "3"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        # mmdc が未インストール or 変換失敗 → コードをそのまま表示
        os.remove(mmd_path)
        return [r"\begin{lstlisting}[language=]", code, r"\end{lstlisting}"]

    os.remove(mmd_path)

    png_latex = png_path.replace("\\", "/")
    return [
        # [H] で「その場に強制配置」（float パッケージが必要）
        "\\begin{figure}[H]",
        "  \\centering",
        f"  \\includegraphics[width={fig_width}]{{{png_latex}}}",
        "\\end{figure}",
    ]

def convert(md_text: str, headings: dict = None, src_prefix: str = "") -> str:
    """Markdownテキスト全体をLaTeXに変換する
    src_prefix: ソースファイル名（stem）。Mermaid 画像のファイル名衝突を防ぐために使用。"""
    if headings is None:
        headings = HEADINGS["chapter"]

    # 索引タグ <idx>ワード</idx> → \index{ワード}
    # ※ コードブロック内の <idx> は処理されない（仕様）
    md_text = re.sub(r"<idx>(.*?)</idx>", lambda m: "\\index{" + m.group(1) + "}", md_text)

    lines = md_text.splitlines()
    output = []
    i = 0
    mermaid_counter = 0

    while i < len(lines):
        line = lines[i]

        # コードブロック ```lang ... ```
        if line.startswith("```"):
            lang = line[3:].strip()
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if lang.lower() == "mermaid":
                fig_lines = render_mermaid("\n".join(code_lines), "images", mermaid_counter, src_prefix)
                output.extend(fig_lines)
                mermaid_counter += 1
            else:
                lang_lower = lang.lower()
                if lang and lang_lower in _LANG_ALIAS:
                    lang_opt = f"[language={_LANG_ALIAS[lang_lower]}]"
                elif lang and lang_lower in _LISTINGS_LANGS:
                    lang_opt = f"[language={lang}]"
                else:
                    lang_opt = ""
                output.append(f"\\begin{{lstlisting}}{lang_opt}")
                output.extend(code_lines)
                output.append("\\end{lstlisting}")
            i += 1
            continue

        # テーブル
        if "|" in line and i + 1 < len(lines) and re.match(r"[\|\s:\-]+$", lines[i + 1]):
            table_lines = [line]
            i += 1
            while i < len(lines) and "|" in lines[i]:
                table_lines.append(lines[i])
                i += 1
            output.append(convert_table(table_lines))
            output.append("")
            continue

        # 見出し
        m = re.match(r"^(#{1,6})\s+(.+)$", line)
        if m:
            level = len(m.group(1))
            title = convert_inline(m.group(2).strip())
            cmd = headings.get(level)
            if cmd in (r"\paragraph", r"\subparagraph", None):
                # titlesec と衝突するため太字インライン見出しで代替
                output.append(r"\medskip\noindent\textbf{" + title + r"}\par\noindent")
            else:
                output.append(f"{cmd}{{{title}}}")
            i += 1
            continue

        # リスト（番号付き・箇条書き・混在をまとめて収集）
        # 番号付き項目の直後にインデントされた箇条書きが続く場合も1ブロックとして扱う
        if re.match(r"^\s*(\d+\.\s+|[*\-+]\s+)", line):
            block = []
            while i < len(lines) and re.match(r"^\s*(\d+\.\s+|[*\-+]\s+)", lines[i]):
                block.append(lines[i])
                i += 1
            output.extend(convert_list(block))
            output.append("")
            continue

        # GitHub Alerts （NOTE / TIP / WARNING）および通常の引用
        if re.match(r"^>\s?", line):
            # 1行目からキーワードを検出
            first_content = re.sub(r"^>\s?", "", line).strip()
            alert_match = re.match(r"^\[!(NOTE|TIP|WARNING)\]$", first_content, re.IGNORECASE)

            if alert_match:
                env = alert_match.group(1).lower()   # note / tip / warning
                i += 1  # キーワード行を読み飛ばす
                body_lines = []
                while i < len(lines) and re.match(r"^>\s?", lines[i]):
                    content = re.sub(r"^>\s?", "", lines[i])
                    if content.strip():
                        body_lines.append(convert_inline(content))
                    i += 1
                output.append(f"\\begin{{{env}}}")
                output.extend(body_lines)
                output.append(f"\\end{{{env}}}")
                output.append("")
            else:
                # 通常の引用ブロック
                quote_lines = []
                while i < len(lines) and re.match(r"^>\s?", lines[i]):
                    content = re.sub(r"^>\s?", "", lines[i])
                    if content.strip():
                        quote_lines.append(convert_inline(content))
                    i += 1
                if quote_lines:
                    output.append("\\begin{quote}")
                    output.extend(quote_lines)
                    output.append("\\end{quote}")
                    output.append("")
            continue

        # 画像  ![alt](path) または ![alt](path){ width=90% }
        m = re.match(r"^!\[(.+?)\]\((.+?)\)(?:\s*\{([^}]*)\})?$", line.strip())
        if m:
            alt, path, attrs = m.group(1), m.group(2), m.group(3) or ""
            width = _parse_image_width(attrs)
            output.append("\\begin{figure}[htbp]")
            output.append("  \\centering")
            output.append(f"  \\includegraphics[width={width}]{{{path}}}")
            output.append(f"  \\caption{{{alt}}}")
            output.append("\\end{figure}")
            i += 1
            continue

        # 水平線
        if re.match(r"^[-*_]{3,}\s*$", line):
            output.append("\\medskip")
            i += 1
            continue

        # 空行
        if line.strip() == "":
            output.append("")
            i += 1
            continue

        # 通常テキスト
        output.append(convert_inline(line))
        i += 1

    return "\n".join(output)


def _mermaid_prefix(src: Path) -> str:
    """Mermaid 画像名の衝突防止プレフィックス。
    同名ファイル（例: 各サブフォルダの DESIGN.md）が同じ PNG 名にならないよう、
    相対パスのディレクトリ部も含める（breach_checker/DESIGN.md -> breach_checker_DESIGN）。
    絶対パス（md2pdf は絶対パスを渡す）ではファイル名(stem)のみを使う。
    先頭に anchor ('/') が残ると画像パスが os.path.join でルート直下の絶対パスに
    なり書き込みに失敗するため。単一ファイル変換なので名前衝突の心配はない。"""
    p = src.with_suffix("")
    if p.is_absolute():
        return p.name
    return "_".join(p.parts)


def main():
    parser = argparse.ArgumentParser(description="Markdown -> LaTeX 変換（章ファイル専用）")
    parser.add_argument("inputs", nargs="+", help="入力 .md ファイル（複数可）")
    parser.add_argument("-o", "--output", help="出力ファイル名（入力が1つの場合のみ有効）")
    parser.add_argument(
        "--top-level",
        choices=["chapter", "section"],
        default="chapter",
        dest="top_level",
        help="# の変換先（chapter: \\chapter, section: \\section）",
    )
    args = parser.parse_args()

    headings = HEADINGS[args.top_level]
    paths = [Path(p) for p in args.inputs]

    if len(paths) == 1:
        src = paths[0]
        dst = Path(args.output) if args.output else src.with_suffix(".tex")
        dst.write_text(convert(src.read_text(encoding="utf-8"), headings, _mermaid_prefix(src)), encoding="utf-8")
    else:
        for src in paths:
            dst = src.with_suffix(".tex")
            dst.write_text(convert(src.read_text(encoding="utf-8"), headings, _mermaid_prefix(src)), encoding="utf-8")


if __name__ == "__main__":
    main()
