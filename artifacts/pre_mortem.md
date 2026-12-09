# Pre-mortem

Imagine it is Demo Day and the project has failed. What happened? Each risk below ends in a clause that is binding: it is also in `GOVERNANCE.md` and is checked by a test, a gate or a named person.

Reconstructed 2026-12-08 from what the team has measured; the team should add risks from the gallery walk.

| # | How it fails | Likelihood / impact | Binding governance clause | How it is checked |
|---|---|---|---|---|
| 1 | The chair acts on a wrong finding (a quote from the wrong department's section, as in the BIO-205 and BIO-365 findings) | Medium / High | Every finding is labeled a "possible problem" and carries a source she can open. Until a Critic or department-match check exists, the team confirms each prerequisite finding against the catalog PDF before the report is shared. The tool never edits, sends or schedules anything | Report format test; Critic stage or department-match check (decision D15) |
| 2 | Personnel information reaches a model or a report | Low / Very high | Only allowlisted columns are read; the faculty sheet and comment columns are never opened; remarks in read cells are withheld; no staffing data without the chair's written approval | Counterfactual probe (5 attribute variants plus 5 leak variants); CI test with a canary; `[withheld]` cell addresses listed in every report |
| 3 | The chair reads "no findings" as "the plan is fine" | Medium / High | The report always lists what was not checked (rooms, times, instructors, prerequisite logic, major rules). Recall claims are stated only for the seeded tests | "Not checked in this version" section; limitation text in the brief |
| 4 | A model update or a changed setting silently changes behavior | Medium / Medium | Model name, model digest, seeds, temperatures and round budget live in `config.json`; any change requires re-running the evaluation and recording the result | `check_model` in the CLI; evaluation command in the release checklist |
| 5 | The model invents catalog text that sounds right | Medium / High | A rule is accepted only if its quote appears word for word in a retrieved passage; otherwise the course is marked "needs review" | `verify_quote` gate; test with a fabricating model |
| 6 | The chair's unwritten conventions drift (what counts as implied) | Medium / Low | The implied-prerequisite list is owned by the chair, stored in `assumed_prereqs.json`, and listed in each report | Report section "Treated as implied" |
| 7 | Scope creeps into planning staff or ranking people | Low / High | Prohibited uses in `GOVERNANCE.md`: not for evaluating, scheduling or assigning people | Review before any planner feature |
| 8 | Live demo fails | Medium / Medium | The demo runs with the offline mock path as a fallback and a recorded run; the limitation is disclosed on stage | Rehearsal on the presentation machine |
| 9 | A teammate cannot explain a part they did not build | Medium / Medium | Each member is primary author of one section of each deliverable and walks the team through one stage before Demo Day | Walkthrough log in the sprint notes |
| 10 | The chair treats a draft schedule as final, or it assigns someone who is unavailable | Medium / High | The draft is labeled a first draft; instructors come only from the sheet's own list; courses with no listed instructor say "needs instructor"; availability reaches the planner only from the chair as yes/no | Planner tests (no guessed instructors); report header; verification line |
| 11 | Initials in planner output leak into a public place | Low / High | Planner output is private and never committed; `.gitignore` covers `plan_out/` | `.gitignore`; release checklist |
