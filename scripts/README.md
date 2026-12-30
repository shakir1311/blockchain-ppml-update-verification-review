# The extraction of the text of a publication

`run_extraction.sh` runs the steps in order: extraction, optical character recognition, verification of every page against its picture, division into sections, and the audit. `setup_env.sh` prepares the environment. The subfolders hold shared functions.

| Script | Purpose |
|---|---|
| `check_extraction.py` | Audit of the mechanical extraction: every page of every paper is checked again, from the PDF itself. |
| `corpus.py` | Shared helpers for the extraction mechanism: where the corpus is, which PDFs are in scope, which folder belongs to a paper, and the manifest that gives every paper a stable ID. |
| `extract_corpus.py` | Run extract_paper.py on every paper in the manifest, or on the papers named, several at a time. |
| `extract_paper.py` | Extract one PDF into a self-contained, fully analysable folder. |
| `ocr_scanned.py` | OCR the pages of an extraction that carry no text layer. |
| `page_text.py` | The text of every page, taken from standard tools, and the evidence that its reading order is right. |
| `run_extraction.sh` | The mechanical half of the extraction, for the whole corpus or for another manifest of the same form. |
| `sections.py` | Break the verified full text of a paper into its sections — a step of the extraction pipeline (run_extraction.sh, after verify_ocr.py and before check_extraction.py). |
| `setup_env.sh` | Create the local Python environment used by the extraction scripts. |
| `verify_ocr.py` | Verify the reading text of every page against local OCR of the rendered page — what a reader sees on it. |
