# Journal manuscript, version 2.0 (IEEE format, target journal: IEEE Access)

Reproducing a smart-meter building performance-class classifier on BDG2 and
evaluating it on unseen buildings and unseen sites.

| Version | Files | Notes |
| --- | --- | --- |
| 2.0 (current) | `Journal_Manuscript_v2.pdf` (same file as `Journal_Manuscript.pdf`), `main.tex` | 12 pages, revised against `newguide.pdf` |
| 1 | `archive/v1/` | 33 pages, with the full feature list, all settings and all diagnostic tables |

- `main.tex`: manuscript, `\documentclass[journal]{IEEEtran}`. The three diagrams are TikZ code in this file.
- `references.bib`: reference list; each DOI is printed in the list.
- `tables/`: result tables, written by `make_tables.py` from `reports/*.json`. Do not edit by hand.
- `figures/`: result charts and `round2_pooled.json`, written by `make_figures.py` from `reports/*.json`.

## Build

Needs TeX Live with `IEEEtran`, `tikz`, `algorithms`, `algorithmicx`, `stfloats`, `microtype` and `latexmk`.
Run from the repository root (figures first, because the tables read `round2_pooled.json`):

    python paper/make_figures.py
    python paper/make_tables.py
    cd paper
    latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
    cp main.pdf Journal_Manuscript.pdf && cp main.pdf Journal_Manuscript_v2.pdf

On Overleaf, upload this folder, choose pdfLaTeX and `main.tex`, and recompile.
