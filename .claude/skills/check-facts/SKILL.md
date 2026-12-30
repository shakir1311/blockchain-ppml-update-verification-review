---
name: check-facts
description: Checks statements against the original PDFs they are about - every sentence, table cell and value of a paper, plan, poster or report, or any list of claims - with two independent Sonnet 5.5 readers, a third who decides every doubt on the page, planted errors that measure the readers, and a printable report. One script does it all. Use whenever facts, citations, tables or figures are to be checked against their sources, before any version is emitted, after records change, or when one statement is in doubt.
argument-hint: "[version | document | claims file | a quoted statement | study ID | 'references']"
---

# Check facts against the original PDFs

A standing procedure of the workspace; *"no random checks - check everything 100%"*).
The script is `.claude/skills/check-facts/fact_check.py`; it runs from the terminal, from another script or from this skill, and it only reads and reports.

## The one command

```
python3 .claude/skills/check-facts/fact_check.py run NAME --document paper.md --sources sources.csv        every sentence that cites a source
python3 .claude/skills/check-facts/fact_check.py run NAME --claims claims.csv --sources sources.csv        a list: source, statement [, field, meaning]
```

`sources.csv` has the columns `key,path` (a PDF or an extracted folder); keys that are folder names of the workspace need no entry. Useful options: `--definitions rules.txt` (how categories are to be judged), `--since EARLIER` (statements already
confirmed and unchanged are not read again), `--only KEY,KEY`, `--jobs 12`. An interrupted check is started again with `read NAME`, `judge NAME`, `report NAME`. Results: `fact-checks/NAME/REPORT.html` (printable, every passage linked to its page
in the PDF) and `REPORT.json`. Exit code 0 means that nothing is wrong and nothing is unread; 1 means that something must be corrected or was not read, so that a build can stop on it.

**The paper for Computer Science Review:** its statements come from the records, table cells, figure memberships and long citation lists included:

```
scripts/.venv/bin/python csr-review/tools/audit.py export NAME
python3 .claude/skills/check-facts/fact_check.py run NAME --claims fact-checks/input/NAME-claims.json --sources fact-checks/input/NAME-sources.json --definitions fact-checks/input/NAME-definitions.txt --since EARLIER --jobs 16
```

## How it works

1. A PDF without a verified text first goes through `scripts/run_extraction.sh` (OCR-verified text and page pictures); never an ad hoc extraction.
2. Two readers compare every statement with the full text; for numbers in tables and figures they open the picture of the page or the PDF itself. Each confirmation needs a page and a quotation, and the script looks for the quotation on that page.
3. In about a third of the packets of each reader one statement is made false on purpose (`--plant`), and only in a value that the source itself states: never a count of the review ("35 designs"), a value of another work or the number of a list item, which a reader of one source cannot check (: such plants had made the share of version 4 fall to 33%). The share of these that the reader finds is printed in the report; below 90% the check is repeated or the statements are cut into smaller packets.
4. Every doubt, and every confirmation without a quotation that stands on its page, goes to a third reader, who decides on the page.

## What Claude does with the result

- **Read every finding on its page before anything is changed.** A finding is a proposal. If several findings point to one unclear definition, the definition is sharpened and every source is read again by it; single values are not patched.
- **Correct through the records**, with page and quotation, the state before kept in history and the change logged; then rebuild tables, figures and text from the records, and check again with `--since`.
- **Report plainly:** how many statements, how many wrong, how many planted errors were found, what was not checked. Never "100% correct": say what was compared, by whom, and what the author still has to confirm.
- A value confirmed by the readers is not "verified by the author"; the text says so only when the log shows it.

## Other checks

- **One statement:** a claims file of one line, or read the passage directly and answer with the page and the words.
- **Counting:** a recount of tables and figures with code of its own, from the delivered files (example: `scratch/2026-12-30-audit/recount.py`). The readers check the entries, the recount checks the sums; both are needed.
- **References:** with a DOI, title, authors, year, retractions and corrections against Crossref (`scratch/2026-12-30-audit/refs.py`; for the IEEE Access version `check_refs_crossref.py`). Without a DOI, RefChecker: `csr-review/environments/refchecker/bin/academic-refchecker --paper refs.bib`.
- **IEEE Access version (V131 and earlier):** its own tools remain (`fact_check_packets.py`, `verify_items.py`, `claims_audit.py`, `apply_record_fixes.py`).
- **Novelty claims** ("to our knowledge, no earlier survey"): tested against the closest surveys by name, excluded ones included.
