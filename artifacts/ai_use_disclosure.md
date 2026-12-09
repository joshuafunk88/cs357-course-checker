# AI-use disclosure (final submission draft)

Each member must read this, correct it for their own use, and sign. The proposal's disclosure should be compared with this one.

| What was AI-assisted | Tool | Why we used it there | How the output was verified |
|---|---|---|---|
| Writing and revising the pipeline code, the evaluation harness, the scorer, the bias probe, the token ledger and the estimate script | Claude (Anthropic), in a hosted coding session | The instructor allows AI use in this course; it let a three-person team build and test more in the available time | Offline mock tests (now `pytest`, 13 tests); Josh ran every evaluation on his own machine against the real local model and reported the output; results were re-scored from saved files; numbers in documents were recomputed from the raw result and trace files |
| Analysis of evaluation results and drafting of the update document, this report folder, GOVERNANCE.md, decision log, pre-mortem and README drafts | Claude | Speed, and a consistent structure across documents | Every figure checked against `eval_results`, `tokens.csv` and trace files; the team reviews and edits before submission. The decision log and pre-mortem are labeled as reconstructed |
| Hand adjudication of one baseline run and the scorer rules | Team members (human) with Claude's drafts | A human check on the automatic scorer | Compared by hand against the scorer's per-run result |

**Corrections found during the work, kept visible:** the first scorer over-credited the baseline, and an early claim about fabricated quotes was too high; both were corrected and re-measured (`decision_log.md`, D11).

**Not AI-assisted:** the interview answers from the chair; the team's decisions (direction, scope, what to exclude); the review of results at team meetings. *[Each member: add anything else you used AI for.]*

**The model inside the system** (qwen3:14b through Ollama, run locally) is a component of the product, not a development aid. Its use is measured in `responsible_ai_report.md`.

Signed: Josh ____  Caroline ____  Micah ____   Date ____
