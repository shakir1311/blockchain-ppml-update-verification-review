# The scripts of the counts, the tables and the figures

`data.py` reads the settled facts, `stats.py` and `extra.py` compute the counts, `displays.py` composes the tables, and `figures.py` and `overview_figures.py` draw the figures.

| Script | Purpose |
|---|---|
| `data.py` | The numbers, groups, tables and citations of the CSR paper, computed from the settled facts (reading/keyfacts/FINAL) and the records of the selection. |
| `displays.py` | The tables of the CSR paper: fixed ones (questions, criteria, techniques), the related surveys, one table of designs for each group of techniques, and the open challenges. |
| `docx_out.py` | The Word version of the CSR paper: one column, numbered sections, real tables with repeated heads, figures, and formulas as Word equations (converted by pandoc). |
| `extra.py` | Counts and sets used by single sentences of the text; every name says what is counted. |
| `figures.py` | Draws the figures of the CSR paper from the numbers of data.py: selection flow, years and domains, roles and stored items, attacks claimed and tested, techniques against verification, quality appraisal, and limitations. |
| `figures_pptx.py` | The figures and the tables of the CSR paper as one editable PowerPoint file, made from the same scripts and numbers as the paper. |
| `make_paper.py` | Builds the CSR paper from parts/*.md: resolves counts, names, citations and cross-references, and writes the text (build/paper.md), the LaTeX version in Elsevier's class with its PDF, and the Word version. |
| `overview_figures.py` | Draws the three overview figures of the CSR paper: the organisation of the review, the process of a round with the places at which techniques, checks and attacks act, and the classification of the included designs with its counts. |
| `render.py` | Renders the resolved text of make_paper.py: LaTeX in Elsevier's class (two columns, as the journal prints) with its PDF, and Word in one column (as the journal accepts). |
| `stats.py` | Every count of the CSR paper (selection flow, techniques, roles, checks, attacks, costs, quality, limitations) and the rows of its study tables, from the settled facts. |
| `supplementary.py` | Writes the supplementary material of the CSR paper as one Excel file: the included studies with their facts, the examination of the content, the results of poisoning experiments, the measured overheads, the studies excluded after the full-text assessment with the criterion not met, and the controls of the search, the selection and the verification (Table S6). |
