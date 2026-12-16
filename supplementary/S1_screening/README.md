# Supplement S1: Search, screening, and coding materials

This supplement accompanies the survey *Artificial Intelligence for Mathematical Reasoning: An Integrated Survey of Language Models, Neuro-symbolic Systems, and Verified Discovery* (arXiv:2606.08728). It documents the search and screening protocol of Section 1.5 of the article and provides executable materials to rerun the search, apply the eligibility criteria, code included works, and audit the reported counts.

Requirements: Python 3.9 or later, standard library only.

## Contents

| File | Purpose |
| --- | --- |
| `queries.csv` | The query for each source and task block, in each source's syntax (5 sources × 5 task blocks × 2 arms = 50 queries). `python collect.py queries` regenerates it. |
| `collect.py` | Retrieves arXiv and ACL Anthology records, imports Scopus, Web of Science, and IEEE Xplore exports, and logs every run with its query, timestamp, reported hits, exported rows, and SHA-256 fingerprints of the raw files. |
| `screen.py` | Builds the decision ledger and a manifest of its record identifiers (deduplication, title and abstract screening, full-text review, coding), checks the ledger against the manifest, validates stage transitions and reasons, computes counts, and exports included records. `python screen.py counts` checks the arithmetic of the screening flow and of the category totals. |
| `codebook.md` | Eligibility criteria (I1–I5, E1–E4, as in Table 4 of the article), the fifteen primary categories with coding and tie-breaking rules (Table 5), and the extraction fields. |
| `screening_counts.json` | Screening counts and primary-category totals of the included corpus (Section 1.5.2, Table 5, Figure 3). |
| `worked_examples.csv`, `example.py` | Six worked examples that apply the codebook to works discussed in the survey, including one exclusion, run through the same ledger and report. |

## Search protocol

- **Sources.** Scopus, Web of Science Core Collection, ACL Anthology, IEEE Xplore, and arXiv (cs.CL, cs.AI, cs.LG, cs.SC, including cross-lists).
- **Fields.** Titles, abstracts, and keywords: `TITLE-ABS-KEY` in Scopus, `TS` in Web of Science, metadata search in IEEE Xplore, `ti`/`abs` in the arXiv API, and title and abstract in the ACL Anthology XML.
- **Query structure.** Each query conjoins one task term (`math word problem`, `geometry solving`, `theorem proving`, `autoformalization`, `mathematical discovery`) with a disjunction of method terms (arm M: `large language model`, `chain-of-thought`, `reinforcement learning`, `multi-agent`, `neuro-symbolic`) or artifact terms (arm A: `Lean`, `proof assistant`, `benchmark`, `process reward model`). The union of the two arms is screened, so a dataset or proof-assistant paper can enter through an artifact term alone.
- **Window.** Searches were run and updated between January 2023 and May 2026, and arXiv was monitored through May 2026. Earlier work enters through citation tracing and targeted inclusion of seminal pre-LLM papers.
- **Citation tracing.** Backward and forward snowballing from the eleven surveys cited in Section 1.5.2: `lu2023survey`, `ahn2024large`, `liu2025mathematicallm`, `wang2025survey`, `yan2025multimodalsurvey`, `guo2024multiagentsurvey`, `yang2024formal`, `li2024dl4tp`, `sundaram2022nlp`, `mukherjee2008review`, `zhang2020gap`.
- **Screening and coding.** Two authors (S.R.R. and M.K.) screened titles and abstracts and then full texts against the eligibility criteria, and recorded for each included work its bibliographic metadata (venue, year, version), topic, and coding fields.

## Quick start (offline)

```console
python screen.py counts
python example.py worked-example-output
```

The first command checks the screening flow (1,847 − 312 = 1,535; 1,535 − 1,089 = 446; 446 − 208 = 238) and the category totals (105 + 35 + 30 + 8 + 60 = 238, with every axis equal to the sum of its categories). The second runs the complete ledger workflow on the six worked examples and writes the source rows, a blank ledger with its manifest, the completed ledger, the included records, and a JSON summary.

## Running the search

1. Print the queries with `python collect.py queries` (or use `queries.csv`).
2. Run the Scopus queries in *Advanced document search*, the Web of Science queries in *Core Collection → Advanced Search*, and the IEEE Xplore queries in *Command Search* with metadata selected. Record the search time, the exact expression, the number of hits displayed, and any filters, and export full records with abstracts. Search help: [Scopus](https://www.elsevier.support/scopus/answer/how-can-i-best-use-the-advanced-search), [Web of Science](https://webofscience.zendesk.com/hc/en-us/articles/26916347018257-Web-of-Science-Core-Collection-Advanced-Search-Field-Tags), [IEEE Xplore](https://ieeexplore.ieee.org/Xplorehelp/downloads/user-guides/IEEE_Xplore_Searching_and_Saving_Searches.pdf).
3. For the ACL Anthology, run `collect.py acl` on the Anthology XML data at a named repository commit ([data access](https://aclanthology.org/faq/#how-can-i-programmatically-access-the-anthologys-data)). Titles and abstracts are searched for whole phrases after case-folding.
4. For arXiv, run `collect.py arxiv`, which queries titles and abstracts in the four categories with first submission up to the end of May 2026, saves every Atom page, and checks the retrieved count against the reported total ([API manual](https://info.arxiv.org/help/api/user-manual.html)).
5. For citation tracing, inspect the reference list of each seed survey (backward) and its citing records in a named citation index (forward), and import the results with `collect.py import`, recording the seed, direction, source, and date.

```console
python collect.py acl C3M acl-anthology/data/xml "commit and coverage of the XML snapshot" runs/acl-C3M
python collect.py arxiv X5A runs/arxiv-X5A
python collect.py import S1M scopus.ris runs/scopus-S1M --searched-utc "YYYY-MM-DDThh:mm:ssZ" --scope "Scopus; all years; filters and export batches" --hits N
python collect.py import B1 traced.csv runs/backward-B1 --source "Backward citation tracing" --query "seed key; references" --searched-utc "YYYY-MM-DDThh:mm:ssZ" --scope "seed version and source" --hits N
```

Imports accept UTF-8 RIS or CSV with the columns `source_id,title,authors,year,venue,publication_date,doi,arxiv,url,abstract` (title required). Every run directory contains `search_log.csv` and `candidates.csv`; the log records the query, search time, reported and exported counts, scope, and fingerprints of the raw files, so a run with fewer exported rows than reported hits is flagged as incomplete.

## Screening and coding

```console
python screen.py prepare decisions.csv runs/acl-C3M runs/arxiv-X5A
python screen.py report decisions.csv
python screen.py report decisions.csv --included included.csv
```

`prepare` merges all run directories into one ledger in which every exported record keeps its own identifier and possible duplicates are flagged by DOI, arXiv identifier, accession, or normalized title and year. Decisions are entered in the ledger following `codebook.md`: deduplication, title and abstract screening (`advance`/`exclude` with a reason), full-text review (`include`/`exclude` with evidence), and coding (primary category, optional secondary categories, and the extraction fields). `prepare` also writes `decisions.csv.manifest.json`, the list of every prepared record identifier. `report` checks the ledger against it and stops if a prepared row is missing, repeated, or not from the prepared runs; it then checks stage order and reasons, lists pending decisions, tallies primary categories once per included work, and exports the included records. `"complete": true` therefore means that every prepared row is present exactly once and carries a final decision. Pass `--manifest` when the completed ledger has a different file name from the prepared one, as `example.py` does.

Database indexing and coverage change over time, so a rerun returns its own counts; the run logs record what each search retrieved and when.
