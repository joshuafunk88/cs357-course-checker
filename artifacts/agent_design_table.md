# Agent design table (final)

One row per stage. A stage has one job, a typed input, a typed output, and a gate that code (not the model) enforces. Stages hand off structured JSON, never chat history (`src/schemas.py`).

| # | Stage | Kind | Job | Input | Output (handoff) | Tools / retrieval | Gate (enforced by code) | If it fails |
|---|---|---|---|---|---|---|---|---|
| 1 | Intake | code | Read the chair's workbook read-only into plain structures | `.xlsx` | catalog rows, plan rows, formula issues, list of cells set aside | `openpyxl`; allowlist of column headers; `sanitize.py` | Only allowlisted columns are read; the faculty sheet and comment columns are never opened; free text that looks like a remark about a person becomes `[withheld]` | Cell is set aside and its address (not content) is reported |
| 2 | Catalog index | code | Split the catalog PDF text into searchable chunks | catalog PDF text | 1,562 chunks with course label, page, year | `pdftotext`, `catalog_ingest.py`, `catalog_rag.py` search | - | Missing chunk file: located error from the CLI |
| 3 | Rules agent | **model** | For each course, find the catalog sentence that states its prerequisites and quote it | one course + retrieved passages | `{quote, codes}` | retrieval over the chunks; `verify_quote` | G1 the quote must appear word for word in a retrieved passage; G3 the course codes returned must match the codes in the quote; up to 3 rounds, with the failure reason sent back to the model | Rule dropped, course marked "needs review"; no invented rule ever reaches the Checker (fail closed) |
| 4 | Checker | code | Compare plan, chair's sheet and verified catalog rules | parsed workbook + verified rules | findings (id, check, severity, source cell or quoted sentence) | none (plain Python) | Every finding must validate against the finding schema before it is reported | Invalid finding is excluded and counted in the trace |
| 5 | Reporter | **model**, then code | Put each finding into a short plain-language note for the chair | one finding at a time (allowlisted fields) | note text | none | R1 non-empty and at most 70 words; R2 no course code or number not in the finding; R3 no personnel terms; R4 uncertainty in the finding must be kept; up to 3 rounds | Fixed, code-written sentence for that finding (fallback) |
| 6 | Report | code | Order findings, add the citation line, add the "Treated as implied", "Cells set aside" and "Not checked in this version" sections | worded findings | `report.md` | - | - | - |

**Retrieval capability:** stage 3 (catalog chunks, searched by course and year). **Critique stage:** the verify-quote gate on stage 3 and the four Reporter gates on stage 5 (code judges the model's output; the model never grades itself).

**Evaluation harness (outside the flow):** `evaluate.py` runs 10 seeded-error workbooks plus two controls through the pipeline and the one-prompt baseline; `rescore.py` re-scores from the saved results; `bias_probe.py` runs the counterfactual probe; `tokens_ledger.py` and `estimate.py` turn traces into the token, energy, carbon and cost tables.

**Open design question (team decision):** a third model-driven stage, a Critic that checks whether each verified quote actually supports the claim made about it. This targets the "right words, wrong section" failure (failure mode 6 in `failure_modes.md`). Add it only if its effect can be re-measured before submission.

## Planner stages (prototype, `src/planner.py`)

| Stage | Kind | Job | Gate |
|---|---|---|---|
| Demand | code | Courses the chair's sheet says run in each term, plus requirement markers | Sheet-only: uncertain terms go to a review list, not the schedule |
| Staffing | code | Match listed instructors to courses under a load limit, using pseudonymous IDs | Never assigns a person the sheet does not list; no guesses |
| Verify | code (the existing checker) | Run `run_checks` on the draft | Any finding means the planner and checker disagree |
| Coverage | code | Required courses and prerequisites never offered in the horizon; courses with no instructor | Reported, not hidden |

No model is used in the planner yet. A model Explainer (worded rationale per course, gated like the Reporter) is the natural third model stage.
