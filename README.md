# Course-offering checker

A local, read-only tool that checks a Biology department chair's draft term plan against the catalog and her own course sheet, and lists **possible problems with sources** she can open. It never edits files and never contacts anyone. Built for CS357 Foundations of AI (Ursinus College), Direction A: a custom agent team. Team: Josh, Caroline, Micah.

**In 30 seconds.** *What:* a six-stage pipeline (intake, catalog index, Rules agent, Checker, Reporter, report) where code makes every comparison and the model only finds catalog sentences and words the notes. *Why it matters:* checking a plan by hand takes a chair hours, and a single question to a language model found 13 of 33 planted errors while the pipeline found 33 of 33 with checkable sources. *How to run it:* the five commands below.

## Quickstart (offline demo, about a minute, no model needed)

```bash
git clone https://github.com/joshuafunk88/cs357-course-checker && cd cs357-course-checker
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/cli.py --workbook data/demo/demo_workbook.xlsx --chunks data/demo/demo_chunks.jsonl --out out --mock
cat out/report.md
```

The demo uses invented courses and a mock model. For the real model, install [Ollama](https://ollama.com), run `ollama pull qwen3:14b`, and drop `--mock`. Docker: `docker run --rm ghcr.io/<owner>/<repo>:v1.0.0` runs the same demo.

Requirements: `git`, and Python 3.13 with the `venv` and `pip` modules (check with `python3 --version`; older versions are untested; on Ubuntu: `sudo apt install git python3-venv python3-pip`). Also `pdftotext` (poppler) only if you build catalog chunks from a PDF: `python src/catalog_ingest.py catalog.pdf --year 2026-27 --out chunks.jsonl`.

## Configuration (`config.json`)

| Key | Default | Meaning |
|---|---|---|
| `model` | `qwen3:14b` | Ollama model name |
| `model_digest` | `bdbd181c33f2` | Pin: first characters of the digest from `ollama list`; the CLI refuses a mismatch. |
| `host` | `http://localhost:11434` | Ollama address (local) |
| `timeout_s`, `num_ctx` | 300, null | Request timeout, context window |
| `rules_temperature`, `rules_seed` | 0.0, 42 | Rules agent decoding settings |
| `reporter_temperature`, `reporter_seed` | 0.2, 7 | Reporter decoding settings |
| `round_budget` | 3 | Retries per stage before it fails closed |
| `academic_year` | `2026-27` | Catalog year to retrieve |
| `assumed_prereqs_file` | `assumed_prereqs.json` | Prerequisites the chair treats as implied (chair-owned) |

Set `CHECKER_CONFIG` or `--config` to use another file. A broken or missing input produces a located message (file, sheet or Ollama address) and exit code 2.

## Two worked examples

**1. Demo report** (excerpt of `out/report.md` from the quickstart; the offline mock Reporter prepends "Please look at this:", the real model words notes itself):

```
**F04** Please look at this: Number 220 appears 2 times: BIO-220; BIO-220
*Source: Workbook, Spring 2027*
**F05** Please look at this: Upper-level seat total is 78, below the goal of 100 by 22.
*Source: Workbook, Spring 2027, E7*
## Treated as implied (not flagged)
- BIO-205: sheet omits BIO-101Q
```

**2. Abstention.** With a model that invents catalog sentences (`MockModel(rules="fabricate")`, tested in `tests/test_pipeline.py`), no prerequisite finding is produced from them: the quote fails the verbatim check, three tries are spent, and the course is reported as needing review. The system declines rather than hallucinating.

## Schedule planner (prototype)

```bash
python src/planner.py --workbook my_plan.xlsx --terms "Fall 2027,Spring 2028,Fall 2028,Spring 2029" --out plan_out   # output contains initials: keep private
python src/planner_eval.py agreement --workbook my_plan.xlsx
```

Builds a first-draft schedule from the chair's own sheet: what the sheet says runs each term (odd/even years included), instructors the sheet lists for each course (pseudonymous IDs while planning), a load limit assumption, and a horizon-wide list of gaps. The draft is checked by the same checker as the chair's plans. See `GOVERNANCE.md` for what data it reads and never reads.

## Tests and evaluation

```bash
pip install -r requirements-dev.txt && python -m pytest -q      # 28 offline tests, including an end-to-end run and the personnel canary
```

The evaluation harness (`src/evaluate.py`, `rescore.py`, `bias_probe.py`, `tokens_ledger.py`, `estimate.py`) needs the department's workbook layout and the seeded copies. The workbook is private and is **not** in this repository; results and traces are in `artifacts/`.

| Measure | Pipeline | One-prompt baseline |
|---|---|---|
| Planted errors found, 10 tasks x 3 runs | 33 of 33 | 13 of 33 (39%) |
| New findings on control workbooks | 0 | not scored |
| Findings on the unchanged clean workbook | same every run | 14, 23, 47 |
| Tokens per workbook | 21,852 | 14,212 |
| Quotes spliced from two sources or found nowhere | 0 (by construction) | 218 of 752 (29%) |

**Schedule planner (v0.9):** on two terms, the code planner had 0 constraint violations and the one-prompt baseline 4 to 6 per run (missed courses, wrong-term courses). The planner's 0 is true by construction because the scorer uses the planner's own rule; the independent reference is the chair's plans (planner matches 6 of 10 and 9 of 13 of her courses). See `artifacts/planner_results.md`. Bias/privacy probe for the planner: `PYTHONPATH=src python3 src/planner_probe.py WORKBOOK.xlsx "Fall 2027,Spring 2028"`. Chair review sheet: `artifacts/chair_feedback_sheet.md`.

Limits: the seeded errors and the checks were written by the same team, so the independent test (Micah's unseen errors) is pending; the baseline scorer was written after its first run; one model and one workbook so far.

## Repository map

| Path | What |
|---|---|
| `src/cli.py`, `config.py` | Entry point; configuration |
| `src/parse_workbook.py`, `sanitize.py` | Intake: allowlisted read; personnel-safe text |
| `src/catalog_ingest.py`, `catalog_rag.py` | Catalog chunks, retrieval, `verify_quote` |
| `src/rules_agent.py`, `prereq_check.py`, `topics_check.py` | Rules agent loop; prerequisite comparison; lettered sections |
| `src/run_checks.py` | The deterministic checks (15 kinds) |
| `src/reporter.py`, `schemas.py`, `trace.py`, `llm.py`, `mock_llm.py`, `pipeline.py` | Reporter and gates; handoff schemas; trace log; model access; offline mocks; orchestration |
| `src/seeds.py`, `make_seeded.py`, `baseline.py`, `scoring.py`, `evaluate.py`, `rescore.py` | Evaluation harness |
| `src/bias_probe.py`, `tokens_ledger.py`, `estimate.py` | Bias probe; token ledger; energy, carbon and cost estimate |
| `data/demo/` | Invented demo workbook, catalog PDF and chunks (`tools/make_demo.py` rebuilds them) |
| `GOVERNANCE.md`, `DESIGN.md` | Governance; design and module reference |
| `artifacts/` | Agent design table, decision log, pre-mortem, failure modes, Responsible AI report, trace walkthrough, token ledger, disclosure, release checklist, partner brief, demo outline |

## Who did what

| Member | Primary author of | Roles held (by sprint) |
|---|---|---|
| Josh | *[fill in]* | *[fill in]* |
| Caroline | *[fill in]* | *[fill in]* |
| Micah | *[fill in]* | *[fill in]* |

## License

MIT (see `LICENSE`): short, permissive, and it lets other departments reuse the checker with attribution; the cost is that anyone may reuse it without sharing changes.

---

# Submission answers

**1. What we did, how, challenges and solutions.** We built a checker for a department chair's term plan. We first built a one-prompt baseline, then a pipeline in which code does every comparison and a local model only finds and quotes catalog sentences and words the notes, with gates around the model. Challenges and what we did: the baseline spliced quotes and varied run to run (we replaced model comparison with code and added a verbatim-quote gate); personnel text could leak through cells we read (an intake sanitizer, re-measured with a counterfactual probe); a runaway generation crashed an evaluation (a length cap, recorded failures and resume); our first scorer over-credited the baseline (we rewrote it and retracted a claim); the chair's unwritten rules (odd/even means the calendar year; BIO-101Q is implied) came from asking her. Details: `artifacts/failure_modes.md`, `decision_log.md`.

**2. Questions asked in the assignment.** Answered in `artifacts/` (design table, failure modes, Responsible AI report, pre-mortem, decision log) and in the report.

**3. Collaboration.** Team of three: Josh, Caroline, Micah. *[Each member certifies their own contribution.]*

**4. Material not originally written by us.** Python standard library, `openpyxl`, `pdftotext` (poppler), Ollama and the Qwen3-14B model, `pytest`, `reportlab` (demo PDF only); the energy-estimate script follows the course's `estimate.py` template. Much of the code and documentation was drafted with Claude (see `artifacts/ai_use_disclosure.md`).

**5. Hours.** *[Each member: approximate hours.]*

**6. Overall impression.** *[Each member.]*

**7. Self-assessed grade, by rubric item.** *Draft from the evidence on Dec 8; the team should revise after the open items close.*
- *Approach (15%):* Progressing to Proficient. Baseline, frozen tasks, seven documented failure modes and two re-measured mitigations are in place; the decision log names rejected alternatives but was reconstructed, and the Stakeholder Brief and Literature Review need explicit citations.
- *Process and Professionalism (16%):* *[team to assess from its own agendas, notes, check-ins, timeline and commit history]*.
- *Product (19%):* Progressing now. The system runs offline from a clean checkout, with pinned configuration, tests, CI and a publish workflow; still to confirm: CI green on the submission SHA, a stranger's run of the README, the model digest pin, the published image, and the partner-facing brief in use.
- *Responsible AI Report (10%):* Progressing to Proficient. All four areas are measured; the power draw is assumed, not measured, and the bias probe has not yet been run on the baseline.
- *Define Problem (8%):* Proficient. Problem statement in the update document with the chair's conventions as context factors.
- *Identify Strategies (6%):* Progressing to Proficient (directions A, B and C and the monolith were weighed; record the Direction B and C reasoning in the proposal's own words).
- *Propose Solutions (7%):* Proficient if the ethical dimension (personnel privacy, no consequential actions) is stated in the proposal text.
- *Evaluate Potential Solutions (7%):* Progressing: decision log and pre-mortem exist; add the gallery-walk risks.
- *Implement Solution (6%):* Proficient: the sprints produced a running, evaluated system that handles the chair's conventions.
- *Evaluate Outcomes (6%):* Proficient if the limitations and next steps (independent test, exceptions list, planning direction) are kept in the final report.

**8. Other concerns.** Open: the BIO-205 and BIO-365 findings may quote another department's section; the model digest is not pinned yet; the Dockerfile and workflows have not been run on GitHub.

**9. Outside resources, including generative AI.** See `artifacts/ai_use_disclosure.md`.
