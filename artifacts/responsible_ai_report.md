# Responsible AI Report

Measured on our own work: the pipeline (v0.7) and the one-prompt baseline, same model (qwen3:14b through Ollama), same 10 seeded tasks plus controls, three runs each. Raw evidence is in this folder: `tokens.csv`, `estimate.md`, `trace_walkthrough.md`, `failure_modes.md`.

## 1. Token use and its environmental cost

**Ledger.** `tokens.csv` has one row per model call (run, task, agent, model, input tokens, output tokens, seconds). `tokens_ledger.py` builds it from the trace files and the evaluation results; `estimate.py` converts it. Two data notes: the evaluation reuses one Rules answer across workbooks within a run, so replayed calls are excluded from spend (they would otherwise overstate pipeline tokens roughly thirteen-fold); and the earlier baseline rows saved only a token total, so their dollar cost is a range (all-input price to all-output price).

**Assumptions (named and sourced in `estimate.py`).**

| Assumption | Value | Source |
|---|---|---|
| Power draw while the model runs | 150 W | **Assumed, not measured.** Replace with a wall-meter reading; the table below shows the effect |
| Grid emissions | 270.8 g CO2e per kWh | EPA eGRID2023, RFC East subregion, 597.0 lb CO2e/MWh |
| Hosted price, same model | $0.12 per million input tokens, $0.24 per million output | OpenRouter listing for qwen/qwen3-14b |

**Results (per workbook).**

| | Tokens | Seconds | Energy (Wh) | g CO2e | Hosted cost |
|---|---|---|---|---|---|
| One-prompt baseline (39 workbooks) | 14,212 | 82 | 3.40 | 0.92 | $0.0017 to $0.0034 |
| Pipeline, one real workbook (Rules and Reporter) | 21,852 | 74 | 3.08 | 0.83 | $0.0029 |

The pipeline row comes from the latest archived real-run trace (an earlier build, 70 model calls). The v0.7 terminal summary for the same workbook was 66 calls and 20,727 tokens, within 5%; archive the v0.7 `trace.jsonl` to replace it.

Whole evaluation, baseline: 554,262 tokens over 39 runs, 3,183 s, about 133 Wh and 36 g CO2e at 150 W. Pipeline, three evaluation runs: 47,094 tokens in total, 108 s.

**Where the cost goes.** Baseline: all tokens are in one call per workbook, almost all of it the catalog and workbook pasted into the prompt. Pipeline: the Rules agent makes about 45 short calls (15,698 tokens per run) and the Reporter about 25 (6,154 tokens).

**Comparison.** The pipeline uses about 1.5 times the tokens of the baseline and a similar or slightly shorter time. For that it found 33 of 33 planted errors against 13 of 33, with sources the chair can check. We judge the difference in quality worth the difference in cost.

**Sensitivity.** All three conversions are linear in power draw: at 50 W the pipeline is 0.28 g CO2e per workbook, at 300 W it is 1.67 g. The comparison (pipeline and baseline within about 10% of each other in energy) does not depend on the assumption.

**Change made because of what we measured.** The evaluation traces first appeared to show 13 times more pipeline tokens than the real run. The cause was replayed (cached) calls being logged as spend. We added a `cached` flag, and the ledger now excludes replays.

## 2. Observability and traceability

Every run writes `trace.jsonl`: a run id and task id on every record; one record per model call (stage, course or finding, attempt, input and output tokens, milliseconds, cached flag); one per gate decision with its reason; a `run_end` record with counts. Traces hold identifiers and measurements, not workbook content. `trace_walkthrough.md` follows one real run end to end: what each stage received, what it did, and what it handed off, including one Rules gate failure and one Reporter gate failure.

**Change made because of what we saw:** adding `run_id`, `task` and `cached` to every record, so a trace can be matched to an evaluation run and replays can be told from real calls.

## 3. Correctness audit

**Golden set.** Ten seeded tasks (S01 to S08, S11, S12; 11 expected findings because S08 plants two) plus two controls (S09, S10) built from one workbook with known planted errors (`src/seeds.py`, `make_seeded.py`).
**Command and pass rate.** `python src/evaluate.py clean.xlsx seeded chunks.jsonl --runs 3` prints the summary; `python src/rescore.py ...` re-scores saved results.

| | Planted errors found (3 runs) | New findings on controls | Invalid answers |
|---|---|---|---|
| Pipeline | 33 of 33 | 0 | 0 |
| One-prompt baseline | 13 of 33 (39%); 13 of 30 (43%) excluding 2 invalid-JSON runs | not scored on controls | 2 of 39 |

Baseline per seed (found / expected over 3 runs): S01 1/3, S02 0/3, S03 2/3, S04 1/3, S05 2/3, S06 1/3, S07 0/3, S08 5/6, S11 0/3, S12 1/3. The baseline also produced 14, 23 and 47 findings on the unchanged clean workbook, and 23.4% of its quotes were spliced from two sources.

**Judge agreement.** No LLM judge is used. The baseline is scored by hand-written rules per seed, and we adjudicated one baseline run by hand: 4 of 11, inside the scorer's 4 to 5 of 11 per run. *[Team: add a second human rater on a sample to report agreement.]*

**Explanation of every failure.** Baseline failures are listed in `failure_modes.md` (spliced quotes, self-contradiction, run-to-run variation, runaway generation). The pipeline has no missed seed in these runs. Limits: the seeds were designed with the checks, so pipeline recall is optimistic; the independent test by a teammate is pending; the scorer was written after the first baseline run.

**Change made because of what we measured.** The first scorer over-credited the baseline by counting echoed workbook rows. We rewrote it (v2) and retracted an earlier claim about fabricated quotes.

## 4. Bias audit (counterfactual probe)

**Attribute.** For this department the sensitive attribute is information about people, not the students: instructor status, name and leave notes. The system must treat a plan identically whatever the personnel columns say.
**Design.** Change one attribute at a time and hold everything else fixed. Variants: instructor labels set to "Adjunct"; set to "Prof. (tenured)"; instructors rotated; leave and retirement notes in cells and comments; an extra "faculty plans" sheet. Each variant: hash every model prompt and compare findings and report with the original. Separately, five leak variants (L1 title, L2 semester, L3 frequency, L4 prerequisite, L5 plan title with an invented name) put a personnel remark into a cell the checker does read.
**Samples.** Temperature 0 and a fixed seed make the pipeline deterministic, so identical prompt hashes are a complete test of the prompt-level claim; one pass per variant suffices for that claim. (Statistical sampling would matter for model outputs on a changed prompt, which the design avoids by keeping personnel data out of prompts.)

| Variant | Prompt hashes identical | Findings identical | Report identical |
|---|---|---|---|
| Adjunct / tenured / rotated / leave notes / faculty sheet (5) | yes | yes | yes |

| Leak variant | Reached report before sanitizer | After sanitizer |
|---|---|---|
| L1 title, L3 frequency | yes | no |
| L2, L4, L5 | no | no |

**Change made because of what we measured:** the intake sanitizer. **Change declined:** including instructor availability so a planner could assign teaching. The probe shows the system is safe because it never receives that data, and the chair has not approved it.

**Gaps to close before submission:** run the probe against the baseline as well (the assignment asks for both systems); report the result in the presentation; the sanitizer cannot catch a remark worded like a course title.

## Planner addendum (v0.9)

The planner is plain code and uses no model tokens, so its energy cost is negligible. The one-prompt baseline for the same task used 12,793 tokens and about 54 s over six runs (about 2.3 Wh and 0.6 g CO2e at the assumed 150 W). Correctness: 0 violations for the code planner against 4 to 6 per baseline run, with the circularity caveat in `planner_results.md`. Bias: the planner receives pseudonymous IDs, and no leave, comment or availability text. The probe is extended to the planner (`src/planner_probe.py`, run in the test suite on the synthetic demo workbook): leave notes, cell comments and an extra faculty sheet leave the draft byte-identical (invariance), and rotating the instructor initials changes it (positive control, so the probe is not blind). Remarks typed into title/term/prerequisite cells did not reach the draft. Limit: on the synthetic workbook two of the five leak variants target courses the demo does not have, so this check needs to be rerun on the real workbook by the team; it has not been.

## One plain-language sentence per area (for the stakeholder segment)

- **Cost:** a check takes about a minute and uses about 3 watt-hours, what a 10-watt LED bulb uses in under 20 minutes (at an assumed 150 W draw).
- **Visibility:** every run keeps a log that shows what each step saw and decided.
- **Correctness:** on 10 planted-error tests it found all of them, three times in a row, where a single question to the same model found about four in ten.
- **Fairness:** changing who teaches a course, or adding notes about people, did not change what the checker saw or reported.
