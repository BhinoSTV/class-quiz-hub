# Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte

| Folder | Contents |
|---|---|
| `01_results_real_data/` | **Chapters_IV-V_Survey_Results.docx** (Results, Conclusions, Recommendations, References built from the recorded survey, N = 51), the anonymized dataset (no names), `results.json`, two figures |
| `02_data_entry/` | `Survey_Data_Entry.xlsx` (blank data-entry workbook: dropdowns, 1-5 validation, live scores) and the script that makes it |
| `03_chapter_builder/` | `build_chapter_iv.py` turns a response CSV into Chapters IV-V + References; `responses_template.csv`; `requirements.txt` |
| `04_exemplar_illustrative_NOT_REAL/` | Illustrative chapter and dataset generated from published effect sizes. **Not real data**; format demonstration only |
| `06_manuscript_package/` | **Complete manuscript** (`output/Manuscript_Complete.docx` + PDF preview): front matter, Chapters I-V, references, appendices; figures; rebuild scripts; checklist of facts to confirm |
| `07_presentation/` | **Defense deck** (27 slides with speaker notes) and printable presenter notes with anticipated Q&A |
| `05_teacher_only/` | Generator of the illustrative data and its built-in "true" effects |

## Rebuild the chapters from the data
```bash
pip install -r 03_chapter_builder/requirements.txt
python 03_chapter_builder/build_chapter_iv.py --data 01_results_real_data/responses_anonymized.csv --out rebuilt --no-prompts
```
To use a corrected workbook: in Excel make `Data_Entry` the active sheet, Save As CSV, drop the `Name` column, then run the command above on that CSV.

## Privacy
The original workbook contains respondent names and is deliberately **not** stored here. Keep names in a separate key file, and do not commit or share raw survey data unless it is anonymized.
