# Makefile

# the top level in MD files
TOPLEVEL=chapter
#TOPLEVEL=section


MD_FILES := $(shell find . -name "*.md")
TEX_FILES := $(MD_FILES:.md=.tex)

# メインのターゲット
all: $(TEX_FILES)
	lualatex main.tex
	@if [ -s main.idx ]; then \
		upmendex main.idx; \
		lualatex main.tex; \
	else \
		echo "main.idx is empty, skipping upmendex"; \
	fi


# MarkdownからTeXへの変換
%.tex: %.md
	md2tex $< -o $@

# 生成物とすべての中間ファイルを削除
clean:
	rm -f $(TEX_FILES)
	# サブディレクトリ内を含むすべての中間ファイルを削除
	find . -name "*.aux" -delete
	find . -name "*.log" -delete
	find . -name "*.toc" -delete
	find . -name "*.out" -delete
	find . -name "*.idx" -delete
	find . -name "*.ilg" -delete
	find . -name "*.ind" -delete

.PHONY: all clean
