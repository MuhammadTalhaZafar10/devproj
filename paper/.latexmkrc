# Build with: latexmk   (pdfLaTeX + BibTeX; see README.md)
$pdf_mode = 1;
$bibtex_use = 2;
$pdflatex = 'pdflatex -interaction=nonstopmode -halt-on-error %O %S';
@default_files = ('main.tex');
