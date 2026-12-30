# Blockchain-based privacy-preserving machine learning with update verification: data and scripts of a systematic literature review

DOI of all versions: https://doi.org/10.5281/zenodo.25775929

This archive contains the data and the scripts of a systematic literature review of 169 blockchain-based designs for privacy-preserving machine learning that conceal and verify the updates of the participants. It permits the reader to trace every count, table and figure of the article to the facts of the individual studies, and to repeat the search and the extraction.

The complete archive, with the list of the records and their screening, is available at https://doi.org/10.5281/zenodo.25775929. The answers in `csr-review/screening/` and the list `csr-review/search/RECORDS.csv` are contained in that archive only; the instructions of the screening (`GUIDE-4Q.md`) are in both.

## Contents

| Location | Content |
|---|---|
| `Supplementary-material.xlsx` | The supplementary tables of the article: facts of the included studies (S1), examination of the updates (S2), poisoning experiments (S3), overheads (S4), excluded reports with the criterion not met (S5) |
| `AI-USE-RECORD.md` | Record of the use of generative AI: tasks, instructions, control of the output, models |
| `csr-review/CRITERIA.md` | The eligibility criteria |
| `csr-review/search/` | Search strings, description of the searches (`SEARCH.md`), numbers of results, test of the strings, and the bibliographic list of the records |
| `csr-review/screening/` | Answers to the screening questions for every record, ranks of the venues, bibliographic data |
| `csr-review/reading/` | The facts of every study with their pages: `keyfacts`, `keys` (who could read an update), `exam` (examination of the content), `evidence` (proofs, experiments, overheads), `objects`, `attacks`, `settings` (domain, blockchain, roles, stored items) and `criteria`. `DECISIONS.json` holds the reason for every value that was decided after the readings differed, and `keyfacts/CORRECTIONS.jsonl` every correction |
| `fact-checks/` | The comparison of every recorded fact with the publication: result, reason and page, and the share of deliberately inserted errors that was detected |
| `csr-review/tools/` | The scripts of the search, the screening, the readings and the comparison; the instructions for the language models stand in these scripts |
| `csr-review/paper/` | The scripts that compute the counts (`data.py`, `stats.py`, `extra.py`), the tables (`displays.py`) and the figures (`figures.py`, `overview_figures.py`) |
| `scripts/` | The extraction of the text of a publication, with the verification of every page by optical character recognition (`run_extraction.sh`), and shared drawing functions |
| `.claude/skills/check-facts/` | The tool that compares statements with the publications that they concern |

## Repetition of the calculations

Python 3.12 or later and the packages of `requirements.txt` are required. The figures are rendered with Google Chrome.

```
python csr-review/paper/stats.py               # every count of the article; writes csr-review/paper/build/stats.json
python csr-review/paper/figures.py             # the charts
python csr-review/paper/overview_figures.py    # the overview figures
```

The scripts that assemble the article (`make_paper.py`, `render.py`, `docx_out.py`, `supplementary.py`) are included for inspection; they require the text of the article, which is not part of this archive. The readings with language models require the publications, which are not included, and the application Claude Code. The models were Claude Opus 5.6, Claude Sonnet 5.6 and Claude Sonnet 5.5 (Anthropic).

## Licence

MIT for the scripts and the data of this archive. The rights to the publications remain with their holders. `EXCLUSIONS.md` states what is not included and why.
