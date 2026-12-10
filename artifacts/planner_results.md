# Schedule planner results (v0.9 prototype)

Run on 2026-12-08 on the chair's anonymized workbook, with the chair's approval for using the instructor initials (approval to be recorded in `GOVERNANCE.md`). Model for the baseline: qwen3:14b through Ollama, same machine as the other evaluations. Output files contain initials and are kept private; only counts and course numbers are reported here.

## Draft produced by the code planner

Fall 2027 to Spring 2029 (4 terms): 50 course offerings, 10 without a listed instructor ("needs instructor"), 1 horizon gap (BIO-150: marked required for two programs, but the sheet gives no term or frequency), 0 findings when the draft is passed through the chair-plan checker. No model tokens are used: the planner is plain code.

## Constraint violations: code planner vs one-prompt baseline

Violations are counted by `planner_eval.violations` against the chair's sheet. Three baseline runs per term.

| Term (courses the sheet says run) | System | Wrong term or parity | Missing course | Invented course | Instructor not listed | Over load | Tokens per run |
|---|---|---|---|---|---|---|---|
| Fall 2027 (9) | Code planner | 0 | 0 | 0 | 0 | 0 | 0 |
| | Baseline, runs 1-3 | 2, 2, 2 | 2, 2, 2 | 0 | 0 | 0 | 2,090 each |
| Spring 2028 (17) | Code planner | 0 | 0 | 0 | 0 | 0 | 0 |
| | Baseline, runs 1-3 | 1, 1, 1 | 4, 5, 5 | 0 | 0 | 0 | 2,185; 2,169; 2,169 |

Baseline cost for all six runs: 12,793 tokens and about 54 s of model time (about 2.3 Wh and 0.6 g CO2e at the assumed 150 W).

## How to read this

- The baseline follows the easy constraints (no invented courses, no unlisted instructors, no overloads) and misses the sheet's term and parity rules: it left out 2 of 9 expected Fall courses and 4 to 5 of 17 Spring courses, and offered courses outside the term.
- **Circularity.** The scorer's definition of what should be offered is the planner's own demand function, so the planner's 0 is true by construction. This measures whether a system follows the sheet's rules, not whether its schedule is good.
- **Independent reference.** The chair's own plans: for Fall 2026 the planner's offerings match 6 of her 10 courses (precision 6 of 7); for Spring 2027, 9 of her 13 (precision 9 of 17). Several differences are term mismatches she told us are intentional (BIO-345, BIO-300, BIO-455W, BIO-419W). Her plans are a reference, not ground truth.
- **Samples.** The three baseline runs are nearly identical (same token counts), so each term is close to one sample, not three. One workbook and two terms.

## Next steps

1. Partner feedback pass: give the chair `draft_schedule.md`; record each correction and triage it (incorporate, disclose, defer). This is the independent test the circular score cannot give.
2. Replace the assumed load limit (2 courses per person per term) with her real limits.
3. Ask for terms and frequencies for BIO-150 and the other courses the sheet leaves blank.
4. Optionally add a gated model Explainer (a worded rationale per course) as a third model stage.
