# Journal manuscript (IEEE Transactions format)

Reproducing a smart-meter building performance-class classifier on BDG2 and
evaluating it on unseen buildings and unseen sites.

- `main.tex`: manuscript, `\documentclass[journal]{IEEEtran}`.
- `references.bib`: reference list (all entries checked against Crossref,
  DataCite and the JMLR and NeurIPS pages; each DOI is printed in the list).
- `figures/`: figure files used by `main.tex` (the results charts are PDFs written by `make_figures.py`;
  the rest are screenshots).
- `make_figures.py`: draws the results charts from `reports/*.json` and the data table; run from the
  repository root with `python paper/make_figures.py` (needs `data/processed/`, see the root `README.md`).
- `Journal_Manuscript.pdf`: compiled manuscript.

## Compile locally

Needs TeX Live with `IEEEtran`, `tikz`, `flushend`, `microtype` and `latexmk`.

    cd paper
    latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
    cp main.pdf Journal_Manuscript.pdf

`.latexmkrc` already selects pdfLaTeX and runs BibTeX.

## Compile on Overleaf

1. New Project > Upload Project, and upload this folder as a zip.
2. Menu > Compiler: pdfLaTeX. Main document: `main.tex`.
3. Recompile. BibTeX runs automatically (bibliography style `IEEEtran`).
