# Supplement S2: Performance audit

This supplement accompanies the survey *Artificial Intelligence for Mathematical Reasoning: An Integrated Survey of Language Models, Neuro-symbolic Systems, and Verified Discovery* (arXiv:2606.08728). It records a systematic check of the performance results the survey reports. Every number in the performance tables of the earlier version, every point of its Figure 14, and the performance and discovery claims in its text was checked against its primary source, together with the protocol, split and version under which it was obtained. The earlier version is arXiv v4; the manuscript first submitted for peer review shares its table and section numbering.

Each row records what the check found and what became of the number in this version. Of the 565 rows, 55 record numbers removed because no primary source supports them, and 19 record numbers not carried forward because their support does not match the split or checkpoint a table uses.

## Files

| File | Contents |
| --- | --- |
| `S2_performance_audit.csv` | One row per number or claim checked. |
| `S2_figure_points.csv` | Every point plotted in Figure 14 of this version, with its report date, protocol, source, citation key and locator. The two files have different units, so their row counts are not added. |

## Columns of `S2_performance_audit.csv`

| Column | Meaning |
| --- | --- |
| `item` | Identifier. The prefix gives the area: P prompting and tools, R reasoning models, F formal proving, G geometry and multimodal, D discovery, T benchmarks across eras. REV marks a check made while revising, and PRE a check of material this version adds. |
| `location_in_earlier_version` | Table, figure or section of arXiv v4 (tables in Roman numerals, sections as in v4), or `not in the earlier version`. |
| `location_in_this_version` | Where the item sits in this version. |
| `status_in_this_version` | Whether the number is reported in this version, removed, or not carried forward. |
| `system`, `benchmark` | The system and benchmark the number describes. |
| `value_in_earlier_version` | The value or claim as it appeared in the earlier version. |
| `verified_value` | The value or statement in the primary source, with the clarification needed to read it. |
| `protocol` | Decoding and selection rule: greedy decoding, one sampled answer, pass@1 averaged over k samples, majority vote, reranking, pass@k with its budget, or tool use. |
| `split_or_version` | Benchmark split, release or version: for example, the MATH test set versus MATH-500, or the Lean release of MiniF2F and PutnamBench. |
| `source`, `source_url`, `source_locator` | Primary source and the table, figure or section that reports the value. Where no source was located, `source_url` says so. |
| `audit_outcome` | One of the outcomes below. |

## Outcomes

| Outcome | Meaning |
| --- | --- |
| verified as reported | The value, attribution and label match the primary source. |
| value verified; protocol, split or date label added | The value matches; this version states the protocol, split or date that the earlier version left implicit. |
| value corrected | This version follows the primary source. |
| attribution corrected | The value is reported, but it belongs to a different system, benchmark split or protocol, and this version attributes it correctly. |
| statement corrected / statement made precise | A textual claim was rewritten to match the source. |
| no traceable primary source; removed or replaced | No primary source supports the value; this version removes it or replaces it with a sourced value. |
| derived from reported values | A difference the authors computed from values the source reports; no significance is claimed. |

## Conventions in this version

- Single-answer results (greedy decoding or one sampled answer) are kept apart from pass@1 estimated as a mean over sampled answers, from consensus or majority voting, and from reranking.
- For formal proving, pass@k is reported with its budget. The proof kernel identifies an accepted proof, so pass@k is a deployable result there; for final-answer benchmarks it presupposes an oracle.
- MATH-500 (the 500-problem subset of Lightman et al., 2023) is never placed under the full MATH test, and AIME, GPQA-Diamond, MiniF2F and PutnamBench results name their version or split.
- Values reported by developers, values compiled by third parties and independent evaluations are marked as such; Table 14 gathers developer-reported results for later frontier systems with the settings each report states.
