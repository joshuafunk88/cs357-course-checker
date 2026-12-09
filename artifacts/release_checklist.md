# Release-readiness checklist (signed by the Evaluator)

Record the commit hash of the version you submit, then tick each item with evidence.

Submission SHA: ______________________   Tag: v1.0.0   Date: ____________

- [ ] CI is green on the submission SHA (link to the run): ________
- [ ] One red run and one green run are shown (publish gate): ________
- [ ] The image is live at its published URL (GHCR): ________
- [ ] A **person**, not an agent, ran the publish step: name ________
- [ ] Package audited before publishing: `git ls-files` shows no `.xlsx` other than `data/demo/demo_workbook.xlsx`; `docker image inspect` and the image contents hold no workbook, credentials or personnel text
- [ ] A classmate followed the README from a clean machine, and it worked: name ________  date ________  time taken ________ (target under 3 minutes)
- [ ] The README names each member's contribution
- [ ] `config.json` pins the model digest (`ollama show qwen3:14b`) and the seeds
- [ ] Evaluation re-run on the frozen tasks; pass rates and token table match the report: ________
- [ ] Bias probe re-run, on the pipeline **and the baseline**; results table matches the report: ________
- [ ] `tokens.csv` covers every evaluation run; `estimate.md` regenerated; the 150 W power draw replaced with a measured value or still labeled assumed
- [ ] v0.7 (or final) real-run `trace.jsonl` archived in this folder
- [ ] `GOVERNANCE.md` matches deployed behavior; change log updated at each sprint boundary
- [ ] Gallery-walk cards and triage (fix, disclose, defer) are in this folder; the "disclose" items are in the report and `GOVERNANCE.md` verbatim
- [ ] Partner feedback pass documented with the triage: ________
- [ ] AI-use disclosure signed by all members
- [ ] All members signed the final milestone

Evaluator signature: ____________________
