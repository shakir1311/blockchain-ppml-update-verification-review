# Eligibility criteria, version 13 ()

One list of criteria, applied to every study alike, in the form used by the reviews of Computer Science Review (`CSR-PRACTICE-2026-12-27.md`) and required by PRISMA 2020 (items 5, 16b and 24c). Decided by the author on
: *"yes, switch to the single set. please please please make sure to follow the practices of such slrs on CSR. Dont invent things."* Versions 10 to 12 are kept unchanged. Criterion 6 was added.

**Inclusion criteria.** A study is included when it meets all six.

| No. | Criterion | Answered by |
|---|---|---|
| 1 | Blockchain: the study proposes a machine learning design of which a blockchain or another distributed ledger is a part | screening question 3 |
| 2 | Update confidentiality: the design conceals the model updates or the training data from the party that combines the updates, by cryptography or a trusted execution environment | screening question 2, full-text question 1 |
| 3 | Update verification: the design verifies the updates, the training or the aggregation | screening question 4, full-text question 4 |
| 4 | It is a peer-reviewed journal, conference or magazine article in English, published from 2020 to the date of the search () | record |
| 5 | The full text is available | record |
| 6 | High-ranked venue: a journal in the first quartile (Q1) of the SCImago Journal Rank 2025 in at least one of its categories, or a conference ranked A*, A or B in ICORE 2026 | `screening/VENUE-RANKS.csv` |

**Exclusion criteria.** Surveys, editorials, posters, theses and preprints; privacy that rests on federated learning or on the blockchain alone, or on noise alone; a blockchain that appears only as background or future work;
retracted articles, duplicates and earlier versions of an included article; workshops, and conferences and journals that stand in neither ranking list.

**Grouping (PRISMA item 5).** The included studies are grouped by the method that conceals the updates (for example homomorphic encryption, secret sharing, masking, trusted execution environment), with one table per group and the
same columns in every table. The setting (IoT, edge, next-generation network, or none) is a column. A statement on the NG-IoT counts only the studies with such a setting.

**Excluded studies (PRISMA item 16b).** Every study excluded after its full text was read is listed in the supplementary material with the criterion that it does not meet.

**What the paper must disclose (PRISMA item 24c).** The criteria were amended during the review. Criterion 6 was added after 346 full texts had been read; it is applied to every study alike, and the number of studies excluded by it is reported. None of the
eight reviews of the journal on file states a ranking (`CSR-PRACTICE-2026-12-27.md`): Sharmin et al. 2026 require peer-reviewed journals, conference proceedings and reputable sources, and Maqour et al. 2026 a minimum number of citations. Version 9 required an IoT, edge or next-generation network setting and did not require verification; the setting ceased to be a
condition, and criteria 2 and 3 took their present form, after the abstracts were screened and most full texts were read. Every study was judged again by the present list, the 45 designs of the earlier version included.

**Citations** decide nothing on eligibility. Citations per year (OpenAlex) order the reading and the choice of the studies discussed in the text.
