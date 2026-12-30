# The applications of the review

Two desktop applications (Python, PySide6) present the answers of the language models beside the records and the publications, so that a person can confirm, correct or decide each of them. The answers of the models are shown in advance; no decision is stored before a person makes it.

The pictures show the applications on copies of the records of the review without the decisions of any person; the counters therefore stand at zero. The answers in the pictures are those of the first reading; the final values stand in `Supplementary-material.xlsx`. The publication in the picture is Wang et al., "MatSwarm: trusted swarm transfer learning driven materials computation for secure big data sharing", Nature Communications 15, 9290 (2024), https://doi.org/10.1038/s41467-024-53431-x, published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## PPML Screening

The application presents the title and the abstract of a record, the passages on which the model relied (underlined), and the answers to the four questions of the screening. A change of an answer changes the outcome: inclusion, assessment of the full text, or exclusion with the question that was answered with no. A decision is stored only when the button is pressed, and every decision is added to a log.

![PPML Screening](docs/screening.png)

## PPML Reading

The application presents the full text of a design beside the answers to seven questions: confidentiality of the updates, role of the ledger, trust assumptions, verification of the updates, coverage of threats, evaluation, and limitations. Its first view shows the recommendation with its reason and the two possible decisions.

![PPML Reading, the decision on a study](docs/reading-decision.png)

Each question has its own view. A selected row opens the page of the publication and outlines the quoted passage. A value can be corrected in the table; the first answer of the model is then kept beside the correction. The quality appraisal follows from the answers and changes with them.

![PPML Reading, one question](docs/reading-question.png)

## Start

The applications read the records in `csr-review/screening/`. This folder is contained in the archive at https://doi.org/10.5281/zenodo.25775929 and must be copied from it.

macOS: open `PPML Screening.command` or `PPML Reading.command`. The first start creates a Python environment in this folder. Other systems:

```
python -m pip install PySide6 PyMuPDF
python csr-review/tools/screening_app_v2.py --set all
python csr-review/tools/reading_app.py
```

The archive contains no abstract, no quotation and no publication (`EXCLUSIONS.md`). PPML Screening therefore shows the bibliographic data and the answers with a link to the publication. PPML Reading shows the publication and the pages after its PDF has been placed in `csr-review/papers/<identifier>/`; the passages are not outlined, because the quotations are absent.

| File | Purpose |
|---|---|
| `../tools/screening_app_v2.py` | PPML Screening |
| `../tools/reading_app.py` | PPML Reading |
| `../../notes-verifier/app.py` | the PDF viewer that PPML Reading uses |
| `../tools/app_screenshots.py` | the pictures of this page |
