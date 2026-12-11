#!/usr/bin/env bash
# Build the paper (IEEE conference format): latex/main.tex -> docs/paper/paper.pdf
#   bash docs/paper/build_paper.sh
# Needs: latexmk and TeX Live with IEEEtran and TikZ
#   (Debian: texlive-latex-extra texlive-pictures texlive-publishers texlive-science latexmk)
# Charts: .venv/bin/python docs/paper/make_figures.py
set -euo pipefail
cd "$(dirname "$0")/latex"

latexmk -g -pdf -interaction=nonstopmode -halt-on-error main.tex
cp main.pdf ../paper.pdf
echo "built: docs/paper/paper.pdf"
