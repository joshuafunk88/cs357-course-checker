# One run, end to end

Source: `real_run_trace.jsonl`, a run of the pipeline on the (anonymized) real workbook. It is the latest archived real-run trace, from a build one step before v0.7, so it has no `run_id` field; traces from the evaluation and from `src/cli.py` carry `run_id` and `task` on every record. Replace this file with a v0.7 trace when one is archived.

| Step | Stage (kind) | What it received | What it did | What it handed off |
|---|---|---|---|---|
| 1 | Intake (code) | the workbook | read allowlisted columns only; skipped the faculty sheet; set aside free-text cells that did not look like a title, frequency or prerequisite list | catalog rows, plan rows, formula issues, list of withheld cell addresses |
| 2 | Checker, deterministic part (code) | parsed workbook | term, parity, duplicate, title, seat-total, formula and expected-but-not-planned checks | findings with workbook sources |
| 3 | Rules agent (model) | one course at a time, plus retrieved catalog passages | proposed the catalog sentence stating the prerequisites; code checked each quote | 45 model calls (14,160 input and 1,538 output tokens, 46.8 s). 40 gates passed, 5 outcomes "model reported no prerequisite", 1 gate failed |
| 3a | Gate failure, BIO-206, attempt 1 | the model's answer | G3: the codes returned (`BIO/HS-205`) did not match the codes in its own quote (`BIO-205`); the reason went back to the model | attempt 2 passed |
| 4 | Checker, prerequisite part (code) | sheet prerequisites and verified rules | compared the two lists; mismatches whose only difference was BIO-101Q or BIO-102Q went to the "Treated as implied" list | prerequisite findings, each with page and quoted sentence |
| 5 | Reporter (model, then code) | one finding at a time (allowlisted fields) | worded a note; gates R1 to R4 checked it | 25 model calls (5,008 input and 1,146 output tokens, 27.1 s). 24 gates passed, 1 failed |
| 5a | Gate failure, finding F04, attempt 1 | the model's note | R4: the finding marks `Fall?` as uncertain, the note did not say so | attempt 2 passed |
| 6 | Report (code) | worded findings | ordered by severity, added the citation line and the "Treated as implied", "Cells set aside" and "Not checked" sections | `report.md` |
| end | `run_end` record | - | 24 findings, 0 invalid, 0 fallbacks | |

Totals from the trace: 70 model calls, 19,168 input and 2,684 output tokens, about 74 s of model time.
