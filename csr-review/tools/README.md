# The scripts of the search, the selection, the extraction and the verification

The scripts are listed in the order of the review. The instructions for the language models stand in the scripts (`GUIDE`). Every script states its use in its header. The name CSR denotes this review.

## Search

| Script | Purpose |
|---|---|
| `search_strings.py` | The search strings of the CSR version, built from four blocks of terms, and their validation: which share of the designs known to be eligible each version of the string would return. |
| `strings_ledger.py` | Update search P-L: the approved blocks of the main searches for privacy, learning and the NG-IoT, joined with a block of ledger terms, for designs and surveys alike, in Scopus and IEEE Xplore. |
| `merge_search.py` | Merges the exports of the CSR search into one list of unique records, and separates the records never screened before from those already held. |
| `combine_sets.py` | Joins the records screened (the pool and the new search) into one set, `all`, designs only, and lists the candidates for full-text assessment. |

## Screening of titles and abstracts

| Script | Purpose |
|---|---|
| `screen4.py` | Screening with the four questions approved (criteria version 10): Claude Sonnet 5.6 answers and quotes, the script derives the recommendation, the author decides in the screening app. |
| `ledger_rescreen.py` | Second title-and-abstract screening of the records excluded, by Claude Sonnet 5.6 with a decision derived by script; the author reviews and decides. |
| `open_abstracts.py` | Second look at the abstracts of the open designs in high-ranked venues (OPEN-REST.csv): a design leaves the review at this stage only when the title, abstract or keywords SHOW that one of criteria 1 to 3 is not met; everything else is read in full. |
| `open_rest.py` | The designs that the abstract screening left open and that fulltext_to_assess.py passed over, because their abstracts name none of five techniques (found by the second referee read): the rank of their venues and the copies already held. |
| `general_designs.py` | Designs without an IoT setting: lists the designs that the abstract screening excluded only because they name no IoT, edge or next-generation network setting, although they conceal the updates by cryptography or an enclave and check them. |
| `venue_rank.py` | The rank of the venue of every paper: a journal by its best quartile in SCImago (SJR 2025, or 2024 where the title is not in the 2025 list), a conference by its rank in ICORE 2026. |

## Full texts

| Script | Purpose |
|---|---|
| `open_access.py` | Which wanted papers of a screening set are free to download: asks OpenAlex by DOI (bibliographic data only) and writes the links beside the list of held papers. |
| `download_list.py` | Writes a printable HTML list of papers that still have to be downloaded by hand, by publisher, with the title, the venue and the link through Abertay. |
| `get_fulltexts.py` | Obtains and files the full texts of the candidates: open-access published versions by their link, the others from the download folder after they were saved in the browser. |
| `make_manifest.py` | Writes the manifest that the extraction pipeline needs for the full texts filed under csr-review/papers/ (one entry per paper that has a PDF and is not yet in an earlier manifest). |
| `bibliography.py` | Fetches the publication details of the designs recommended for inclusion (authors, venue, volume, issue, pages, year) from Crossref by DOI, for the fact sheets and the reference list. |
| `fulltext_to_assess.py` | Lists the designs whose abstracts do not settle criterion 2 or 3 (criteria version 12), so that the full text must be read before they are excluded. |
| `extract_tables.py` | Tables of a paper as data and as pictures: every captioned table detected by Docling, checked against the page, and any doubtful one read from its picture by Claude Sonnet 5.5. |

## Eligibility on the full text

| Script | Purpose |
|---|---|
| `fulltext_eligibility.py` | Full-text eligibility: Claude Sonnet 5.6 answers, from the full text, the screening questions that the abstract left open, each with a quotation and its page; the author decides. |
| `judge_criteria.py` | Judges criteria 1 to 3 (version 13) for a paper on its full text: two independent readings and a third that decides on the page where they differ. |
| `recommendations.py` | Prints Claude's recommendation (include, or exclude with the criterion not met) for every design read, and writes csr-review/reading/RECOMMENDATIONS.csv. |

## Extraction of the facts

| Script | Purpose |
|---|---|
| `reading.py` | Full-text reading with the questions approved (seven for a design, three for a survey): Claude Sonnet 5.6 answers from the verified text with page-cited quotations, a script checks them, and the quality appraisal follows from the answers. |
| `key_facts.py` | Key facts: every fact that the paper uses is read again from the full text, in fixed terms, by two readings that see neither the fact sheet nor each other; the differences are then decided on the page. |
| `key_facts_compare.py` | Compares the two independent readings (O and B) of the key facts with each other and with the fact sheet, field by field, and lists every difference for a decision on the page. |
| `who_can_read.py` | Who could read an individual update in each included design, and who creates the keys: a focused reading of the full text, twice and independently, with a third reading where the two differ. |
| `technique_object.py` | For every included design in which more than one concealing technique was recorded: what does each technique act on? |
| `examination.py` | How the content of a concealed update is examined, how completely this is described, and what it discloses to whom: the central facts of RQ3, read from the full text twice and independently, with a third reading where the two differ. |
| `verification_approach.py` | How each included design examines the content of an update although the combining party cannot read it: a focused reading of the full text, twice and independently, with a third reading where the two differ. |
| `evidence.py` | The evidence that each included design gives: the basis of its confidentiality claim (formal proof, argument, experiment), its consensus mechanism, the results of its poisoning experiments and its measured overheads with their conditions; read from the full text and then tested by a second reader. |
| `attacks.py` | Which attacks the authors of each included design claim to mitigate and which they evaluated in an experiment, by categories that do not overlap: two independent blind readings of the full text and a third where they differ. |
| `settings.py` | The categories of the CSR paper that readers had assigned differently because their definitions were too loose (setting, combining party, blockchain, its roles and stored items, verification apart from the content, basis of the confidentiality claim, code, scale): defined so that they do not overlap, read twice from the full text without knowledge of the earlier values, and settled on the page by a third reading. |

## Verification of the facts

| Script | Purpose |
|---|---|
| `second_read.py` | Second reading: a second reader checks every fact of a design's seven answers against the full text and settles the three eligibility criteria on its own, so that each fact sheet reaches the author verified. |
| `second_read_settle.py` | Applies the settled flags of the second reading to the fact sheets: only what Claude Opus has judged against the page, row by row, never the second reader's word alone. |
| `third_check.py` | Third check of the fact sheets of included designs: every number against the page or its picture, the place of every measurement, and whose data stand on the blockchain. |
| `verify_facts.py` | Tests every value that a table, a figure or a count of the CSR paper uses against the full text of the study: a verifier that did not extract the values judges each one by the definitions and names what is missing. |
| `verify_sentences.py` | Verifies every sentence of the CSR paper that states something about a named study, survey or held source against the full text of that work; the verifier did not write the sentence. |
| `audit.py` | Audits everything that the CSR paper states or counts about each included design against the full text and the page pictures of that design: every table cell, every membership in a counted set, every value of the evidence tables and the supplement, and every sentence, long citation lists included. |
| `audit_others.py` | Audits every sentence of the CSR paper about a work that is not an included design (surveys, background works, standards), and every cell of the table of related surveys, against the full text of that work: two independent readers, and a third who decides on the page. |
| `apply_audit.py` | Applies the findings of the full audit to the records of the designs: every change with its page and quotation, the state before the change kept in reading/history, every change logged in reading/keyfacts/CORRECTIONS.jsonl. |
| `survey_overlap.py` | Counts which included designs are cited by the related surveys of the CSR paper: the complete title (at most 80 letters, without spaces and punctuation) is looked for in the text of each survey. |

## Applications, fact sheets and figures

| Script | Purpose |
|---|---|
| `screening_app_v2.py` | PPML Screening, version 2: the author's app for title-and-abstract screening with four questions, the answers and quoted evidence of Claude Sonnet 5.6 beside each record, and one button to save. |
| `reading_app.py` | PPML Reading: the author's app for the full-text questions (seven for a design, three for a survey), each answer of the language model beside the PDF, to be confirmed or corrected one question at a time. |
| `app_screenshots.py` | Pictures of the two applications of the review on its real records, for the front page of the public repository. |
| `fact_sheets.py` | Writes the fact sheets of every design recommended for inclusion, and the list of designs recommended for exclusion with the criterion not met, as one printable HTML document (portrait and landscape). |
| `fact_sheets_v3.py` | Writes the fact sheets of the included studies from the settled facts that the paper uses: every value with its page and the quotation that shows it, for the author's own check. |
| `find_figures.py` | Finds figures and tables on a subject in every paper held, so that cues are taken from reputed literature before anything of our own is drawn or composed. |
| `problem_figure.py` | Draws the problem of the review as one round of training under three arrangements of the updates (in plaintext, concealed, concealed with a zero-knowledge proof), and marks the stage at which the problem arises. |

## Checks of the text

| Script | Purpose |
|---|---|
| `read_text.py` | The text of the CSR paper for reading, without rendering anything: build/NAME.md as the full build writes it, and build/NAME.read.md, in which every table and figure marker is replaced by its caption, its note and its cells, so that readers see the tables. |
| `terms_csr.py` | Abbreviations of the CSR paper used before their definition, defined twice, or never defined, the critical words a review does not use about included studies, sentences that stand twice, and two clauses joined by a semicolon (L03); read on the built text. |
| `ai_detect_csr.py` | Checks the prose of a built text of the CSR paper with the local open-source AI-text detectors of the IEEE pipeline (scripts/paper_ppml/ai_detect.py), unit by unit. |
| `rathore_lessons_csr.py` | Learns from every read of the CSR paper as Dr Rathore: sorts each correction of the reports in csr-review/paper/reads/ into a lesson of the writing rulebook (.claude/skills/write-as-rathore/LESSONS.md), counts the lessons per read and lists the corrections that no lesson covers, so that a rule is added for them. |
| `changes_doc.py` | The changes of a working draft of the CSR paper against the last delivered version, sentence by sentence, as one printable page for the author's approval: every changed sentence before and after with the changed words marked and the reason of the change, every new sentence, and every removed sentence, each to be accounted for. |
