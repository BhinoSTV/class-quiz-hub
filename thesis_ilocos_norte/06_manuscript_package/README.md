# Manuscript package

`output/Manuscript_Complete.docx` is the complete thesis manuscript (60 pages; PDF preview alongside):
title page, approval sheet, acknowledgment, abstract, table of contents, lists of tables / figures / appendices,
Chapters I-V, references (APA 7), and Appendices A-E. Yellow text in square brackets marks facts only the researcher can supply
(see `TO_CONFIRM_BEFORE_SUBMISSION.md`).

## Layout (assumed, no AMA University template was available)
Letter paper; Times New Roman 12; double-spaced body; left margin 1.5 in, other margins 1 in; front matter numbered i, ii, iii...;
body numbered 1... from Chapter I. Change `LAYOUT` in `build_manuscript.py` (or restyle in Word) once you have the AMA template.

## Rebuild
```bash
pip install -r ../03_chapter_builder/requirements.txt
python make_figures.py        # 4 diagrams + 5 result charts -> figures/
python build_manuscript.py    # -> output/Manuscript_Complete.docx (+ .pdf)
```
Needs LibreOffice (`soffice`) and poppler (`pdftotext`) only to compute page numbers for the contents lists; the page numbers
were computed from a LibreOffice rendering, so in Word right-click the table of contents and choose Update Field if pagination shifts
(the lists of tables and figures are static; adjust by hand or rebuild).

## Files
- `manuscript_text.py`: front matter, Chapters I-III, appendices (edit text here)
- `../03_chapter_builder/build_chapter_iv.py`: Chapters IV-V, generated from `../01_results_real_data/responses_anonymized.csv`
- `make_figures.py`: figures; `figures/`: PNGs
- `CHAPTER_II_CITATION_AUDIT.md`: what happened to each source in the original Chapter II reference list
