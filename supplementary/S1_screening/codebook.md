# Screening and extraction codebook

The eligibility identifiers and primary categories are those of Section 1.5 and Table 5 of the article (Table 4 lists the eligibility criteria). The ledger below records every decision together with its evidence, and the extraction fields record what was coded for each included work.

## Decision ledger

1. **Identity and versions.** Treat each export row as one occurrence. `possible_duplicates` suggests candidates sharing a normalized DOI, version-stripped arXiv ID, identical source accession within a database, or normalized title and year. Confirm that the candidates describe the same work. Inspect authors, versions, title changes and linked publications manually. A shared title or acronym can denote distinct studies. Mark one row `retain` in `dedup_status`, identify the decision maker in `dedup_by`, and link each confirmed duplicate to the retained `record_id` in `duplicate_of` with a brief `dedup_note`. If a more complete version supersedes a work only after full-text inspection, use E2 there and identify the selected version in the evidence field. For cutoff-sensitive cases, record which version was accessible by May 2026.
2. **Title and abstract.** Mark a retained row `advance` or `exclude` in `title_abstract` and identify the screener in `ta_by`. Enter one exclusion code in `ta_reason` for exclusions. Advance cases whose eligibility cannot yet be decided. A generic model paper or psychological background citation requires an explicit mathematical-reasoning contribution to qualify.
3. **Full text.** Enter `include` or `exclude` in `full_text`, `ft_by`, and the paper/version, page, section, table or stable URL supporting the decision in `decision_evidence`. Summarize the relevant finding or missing requirement. Use one primary code in `ft_reason` for an exclusion. I1–I5 denote an unmet eligibility condition when used as exclusion reasons. E1–E4 denote affirmative exclusions. When several apply, choose the one best supported and record other considerations in the evidence note.
4. **Extraction.** For each inclusion, enter `topic` in plain language, one primary category in `primary_code`, optional pipe-separated `secondary_codes`, the extraction fields below, and `coded_by`. Source metadata and version evidence accompany the decision. Use “not applicable” with a reason for a survey or dataset without a performance result. Use “not reported” for a genuinely missing protocol detail. Leave undecided stages blank. The report distinguishes pending records from exclusions.
5. **Responsibilities.** Enter the actual screener or coder identifier at each stage and maintain a local identifier-to-name key. Where two people screen the same records, keep their original ledgers, save a separate reconciled ledger, and record the adjudicator and rationale for disagreements in an accompanying decision note. Agreement estimates require the independent judgments and their common denominator.

| Code | Eligibility condition |
| --- | --- |
| I1 | A mathematical-reasoning method, model, dataset, benchmark or evaluation protocol is proposed, evaluated or analyzed. |
| I2 | The work addresses an in-scope task such as MWPs, geometry, multimodal math, formal proving, autoformalization, discovery or benchmark design. |
| I3 | Eligible sources include peer-reviewed work, workshops and technical reports. For a preprint, document public artifacts, substantial uptake or frontier relevance. |
| I4 | Sufficient evidence consists of quantitative results, a dataset/benchmark contribution, or a survey/theoretical framework central to the taxonomy. A qualitative framework can qualify under the last condition. |
| I5 | The work was publicly accessible by May 2026. Earlier seminal studies are eligible on the same substantive grounds. For near-cutoff work, support the decision with the earliest public version date and source. |
| E1 | General NLP, code generation, scientific QA or education with no specific mathematical-reasoning component. |
| E2 | Duplicate or superseded version of the same contribution. |
| E3 | Abstract-only items, slides, editorials or nonarchival commentary. An official report may qualify when needed to document a frontier release; record why. |
| E4 | Inaccessible full text or insufficient methodological detail for extraction. Record what was unavailable. |

## Coding a contribution

Use the object of the authors' main claim and the evaluation designed to test it. If an article introduces both a solver and a benchmark, identify which contribution organizes its question and experiments. Record the other as secondary and explain the choice in the evidence note. If the choice remains ambiguous, record the alternative for adjudication. Target totals play no role. The totals in Figure 3 count one primary category per work. Secondary codes preserve overlapping roles.

| Axis | Code | Assign when the main contribution concerns… |
| --- | --- | --- |
| Informal text-only | MWP | Mapping verbal quantitative relations into equations, trees, programs or numerical answers in the classical MWP lineage. |
| Informal text-only | MATH_LM | Pretraining or adapting a language model for mathematical content or instructions. |
| Informal text-only | PROMPT | Conditioning, decomposing, sampling or invoking external tools for an informal mathematical solution. |
| Informal text-only | RL | Learning a reasoning policy through reinforcement, outcome rewards or a comparable reasoning-model training procedure. |
| Informal text-only | AGENT | Coordinating multiple roles or agents to produce, critique or select a mathematical solution. |
| Informal text-only | VER | Building, training or evaluating a verifier or process reward model; enter benchmark construction or search as secondary where appropriate. |
| Multimodal and geometry | GPS | A geometry-specific solver or deduction engine. Record symbolic statements, diagrams or both as the actual inputs. |
| Multimodal and geometry | VLM | Grounding a mathematical answer in images, figures, charts or multiple visual inputs with a vision–language model. A general visual solver evaluated on geometry can carry GPS as secondary. |
| Formal reasoning | PROVE | Constructing tactics or proofs and evaluating their acceptance for formal statements. |
| Formal reasoning | FORMALIZE | Translating informal mathematics into a formal language or building libraries and artifacts that enable that translation or proof work. |
| Discovery | SEARCH | Searching executable programs or constructions against a mathematical objective to produce a new witness or improved result. |
| Discovery | OPEN | Proposing, developing, checking or establishing novelty of claims about open problems in a human or machine-assisted workflow. |
| Cross-cutting | BENCH | Designing or auditing a task collection, split, metric or test protocol as the main contribution. |
| Cross-cutting | LANG | Releasing or assessing language-specific or multilingual resources, translations or transfer as the main contribution. |
| Cross-cutting | SURVEY | Synthesizing existing work or supplying a framework used to structure the review. |

## Extraction fields

| Field | Record for the specific paper or reported experiment |
| --- | --- |
| Topic and task | Name the scientific question, then the concrete task and required output, such as a numerical answer, diagram grounding, formal proof or extremal construction. |
| Method | Describe the main intervention and stage, for example grammar-constrained decoding, inference-time retrieval, learned candidate ranking or kernel-checked proof search. |
| Modality | Specify the evidence actually provided to the system, such as text, images, tables, formal statements, proof states or executable program specifications. Geometry alone does not establish image use. |
| Supervision | Record the source and granularity of training or inference feedback, such as matched final answers, annotated intermediate expressions, learned step scores, tactic diagnostics, accepted proofs or human judgment. |
| Benchmark | Name the exact benchmark, split/subset, year or version, and language where relevant. |
| Performance and protocol | Record the reported value, unit and denominator alongside model variant, decoding strategy, number of samples or search budget, selection rule, tools, grader and source locator. For multiple incomparable results, preserve separate descriptions in the field or link an auxiliary experiment-level sheet keyed by `record_id`. |

For worked boundary cases, consult `worked_examples.csv`. Both Inter-GPS and AlphaGeometry receive GPS in the illustration. Their modalities differ because Inter-GPS parses a diagram and text, while AlphaGeometry starts from a formal geometry statement. LeanDojo illustrates a benchmark that also introduces a prover. Cobbe et al. illustrate the converse choice of an evaluation method as primary and GSM8K as secondary. These examples illustrate the decision rules on selected works.
