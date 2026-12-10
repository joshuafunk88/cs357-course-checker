# GOVERNANCE

This document describes what the checker does today. If the behavior changes, this file changes in the same commit (see the change log at the end).

## Scope

The checker reads a draft term plan (an Excel workbook) and the catalog text, and lists **possible** problems for the Biology department chair to review. It reports; the chair decides. It does not edit files, send messages, schedule anything or contact anyone.

## Data handling (sensitive data)

The workbook describes a real department. The team works only with an **anonymized** copy, and this system is built to keep personnel information out of every model and every output.

- **Local only.** Models run on the team's own machine through Ollama (`localhost`). The pipeline makes no other network calls. The mock mode makes none at all.
- **Allowlist intake.** Only named columns are read (course number and name, cross-listing, lab section, semester taught, every year, typical cap, prerequisites; the plan sheets' course, title and capacity columns). The faculty-plans sheet and the comment and instructor columns are never opened.
- **Sanitizer.** Free text inside a column we do read is kept only if it looks like a title, a frequency or a prerequisite list. Anything else, and anything containing a personnel word (leave, sabbatical, FMLA, retirement and similar), becomes `[withheld]`. The report lists the **address** of each withheld cell and never its content.
- **Reporter gate R3** rejects any note that contains a personnel term.
- **Traces store identifiers and measurements** (run id, stage, course label, token counts, gate result, timing), not workbook content.
- **Never commit the real workbook or files derived from it.** `.gitignore` and a CI check block `.xlsx` files other than the synthetic demo. The public repository contains only invented demo data.
- **Instructor approval.** Direction A requires approval for tasks touching sensitive data. Approval recorded: *[team to fill: who approved, when, where it is recorded]*.
- **Schedule planner (prototype, v0.9).** The planner reads one more column of the catalog sheet, the instructor initials listed for each course, and the requirement markers (Department Distribution, program columns marked `req`). Initials are replaced by pseudonymous IDs (F01, F02, ...) during planning and put back by code only when the chair's draft is written. No model is given instructor data in this version (the planner is plain code). **Never read:** the comments column, any faculty sheet, availability, leave, or status labels (adjunct, unconfirmed), which only mean "needs an instructor". **Output contains initials: keep it private; never commit it.** Using this on real faculty data needs the chair's written approval: *[team to record: who approved, when]*.
- **Still excluded:** availability, leave and workload reasons. Availability may be supplied only by the chair, as a per-person yes/no per term with no reasons.

## Human gates and evidence

- The tool takes **no consequential action**, so there is no action to approve. Its output is a report. Findings are worded as possible problems; term mismatches end with "Please confirm this is intended."
- Every finding shows a source: a workbook cell, or a catalog page with the exact quoted sentence.
- A catalog quote is shown only if it appears word for word in a retrieved passage (the evidence hierarchy: direct retrieval citation over a generated summary).
- Findings the code cannot support are not invented. When no catalog sentence can be verified for a course, the course is reported as "needs review", not as a rule (abstention).
- The report always ends with "Not checked in this version" (rooms and times, instructors, prerequisite logic such as and/or or permission of the instructor, major and minor rules, enrollment beyond the workbook's seat totals).
- The chair owns the list of prerequisites treated as implied (`assumed_prereqs.json`, currently BIO-101Q and BIO-102Q). Each report lists the courses where it applied.

## Prohibited uses

- Evaluating or ranking individual people. The planner's output is a first draft for the chair: it assigns only people the sheet already lists for a course, never guesses, and leaves a course marked "needs instructor" when none is listed.
- Making enrollment, staffing or personnel decisions without a human reading the sources.
- Running it unattended and acting on the output.
- Using it on a workbook with personnel notes unless the intake sanitizer is in place and the result is reviewed.

## Change control

- Model name, model digest, temperatures, seeds and the round budget are set in `config.json`. Changing any of them requires re-running the evaluation (`artifacts/release_checklist.md`) and recording the result.
- The CLI refuses to run if the installed model digest differs from a pinned one.

## Schedule planner behavior

- Offers a course in a term only if the chair's own sheet says it runs then (Semester Taught, Every Year, odd or even calendar year).
- Assigns instructors by matching under a per-person load limit. The limit is an **assumption** (default 2 courses per person per term) until the chair supplies real limits.
- Passes every draft through the same checker used on the chair's plans.
- Reports, across the horizon, required courses never offered, prerequisites never offered, and courses with no instructor.
- Not covered: rooms and times, student demand, who is on leave, sequencing within a degree plan, courses whose term the sheet leaves blank.

## Monitoring and incident response

- Every run writes `trace.jsonl` with a run id, every model call, every gate decision and a `run_end` record.
- **Incident:** any report or trace that contains personnel information, an invented quote, or a finding the chair relied on that proved wrong because of the tool.
- **Response:** (1) stop using the affected report; (2) tell the chair and the instructor the same day; (3) delete copies of the affected outputs; (4) add a failing test that reproduces it; (5) fix, re-run the evaluation and the bias probe, and record it in the change log.
- **Contact:** *[team to fill: one named contact and email]*.

## Known limitations

- Pipeline recall (33 of 33 planted errors over three runs) uses seeded errors the team designed. The independent test by a teammate who did not see the seed list is pending.
- The baseline scoring rules were written after the first baseline run.
- The sanitizer cannot catch a personnel remark written to look like an ordinary course title.
- Two prerequisite findings (BIO-205, BIO-365) may quote another department's catalog section. They are unconfirmed until checked against the PDF.
- One model and one workbook have been evaluated.
- Planner: the instructor column is filled for 37 of 82 catalog rows, so some offerings show "needs instructor". The chair's plan sheets use single-letter initials that do not match the catalog sheet's two-letter ones, so current assignments are not used.
- *[Add the gallery-walk "disclose" items here, verbatim.]*

## Change log

| Date | Change | Evidence |
|---|---|---|
| 2026-12-09 | v0.9.4: three deterministic catalog-sheet checks added after the independent hidden-error test (zero capacity, unrecognized frequency, course number out of range); messages never include raw cell text. | 26 tests; `artifacts/independent_test_micah.md` |
| 2026-12-08 | v0.9.2: planner bias/privacy probe added (`src/planner_probe.py`) and run in tests; chair feedback sheet written (feedback not yet received, finals week). | 22 tests |
| 2026-12-08 | v0.9: added the schedule planner prototype; staffing data (instructor initials, requirement markers) is now read behind pseudonymous IDs with the chair's approval; availability, leave and comments remain excluded. | planner tests (21); `artifacts/planner_results.md` |
| 2026-12-08 | First committed version of this document, written to match the v0.7 behavior (sanitizer, gates R1-R4, implied prerequisites, expected-not-planned check). Earlier versions were not committed; see `artifacts/decision_log.md` for the reconstruction. | evaluation 33 of 33; bias probe pass |
