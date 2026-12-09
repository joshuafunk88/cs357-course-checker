# Design and module reference

Audience: a colleague who wants to build, run, or reuse any part of the checker.

## Build and run

1. Python 3.13. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`.
2. Offline demo: `python src/cli.py --workbook data/demo/demo_workbook.xlsx --chunks data/demo/demo_chunks.jsonl --out out --mock`.
3. Real model: install Ollama, `ollama pull qwen3:14b`, put the digest in `config.json`, drop `--mock`.
4. Catalog chunks from a PDF: `python src/catalog_ingest.py catalog.pdf --year 2026-27 --out chunks.jsonl` (needs `pdftotext`).
5. Tests: `pip install -r requirements-dev.txt && python -m pytest -q`.
6. Evaluation (needs the private workbook layout): `python src/make_seeded.py clean.xlsx seeded`, then `python src/evaluate.py clean.xlsx seeded chunks.jsonl --runs 3`, then `python src/rescore.py ...`; costs: `python src/tokens_ledger.py --out tokens.csv --trace p1=eval_trace_p1.jsonl --results eval_results.jsonl` and `python src/estimate.py tokens.csv`.

## Architecture

Six stages hand structured JSON to each other (see `artifacts/agent_design_table.md`). Principle: the model proposes, code verifies, and the model only words what survived. Every model call sits inside a bounded loop (`round_budget`) with gates written in code; when a gate cannot be satisfied the system fails closed (drops the rule, or uses a fixed sentence).

## Modules

| Module | Role | Main functions |
|---|---|---|
| `cli.py` | Entry point; checks the model and the files; writes `report.md`, `pipeline_out.json`, `trace.jsonl` | `main`, `check_model` |
| `config.py` | Reads `config.json` (or `$CHECKER_CONFIG`); defaults; located error on bad JSON | `load_config` |
| `pipeline.py` | Orchestrates the stages | `run(workbook, chunks, llm, trace_path, report, run_id, task)` |
| `parse_workbook.py` | Intake: read the workbook read-only; allowlisted columns; formula evaluator that flags empty references | `parse_workbook`, `parse_catalog_sheet`, `parse_plan_sheet`, `eval_cell` |
| `sanitize.py` | Keeps free text only if it looks like a title, frequency or prerequisite list; otherwise `[withheld]` | `safe_title`, `safe_frequency`, `safe_prereq`, `safe_raw_id` |
| `catalog_ingest.py` | Catalog PDF text to chunks with course label, page and year | `chunk_pages`, `finish` |
| `catalog_rag.py` | Retrieval over chunks; verbatim quote verification | `Catalog.search`, `verify_quote` |
| `rules_agent.py` | The model stage that finds and quotes a course's prerequisite sentence; gates G1 to G3; bounded loop | `get_prereq_rule`, `prereq_codes`, `codes_in` |
| `prereq_check.py` | Compares sheet prerequisites with verified rules; routes chair-implied omissions to notes | `prereq_findings`, `load_assumed` |
| `topics_check.py` | Turns "not in catalog sheet" for lettered sections (BIO-350A/B) into a lower-severity finding citing the catalog's Selected Topics entry | `resolve_topics` |
| `run_checks.py` | The 15 deterministic checks (term, parity, duplicates, titles, cross-listing, seat totals and goal, formulas, expected-but-not-planned) | `run_checks` |
| `schemas.py` | Validators for the handoff formats | `valid_rule`, `valid_finding` |
| `reporter.py` | The model words each finding; gates R1 to R4; code-worded fallback; builds the report sections | `build_report`, `word_finding`, `gate` |
| `trace.py` | JSONL trace with `run_id`, `task`; token summary | `Tracer`, `summarize` |
| `llm.py`, `mock_llm.py` | Ollama client; config-driven wrapper; offline test doubles | `OllamaLLM`, `ConfiguredLLM`, `MockModel` |
| `seeds.py`, `make_seeded.py` | Seeded-error definitions and workbook copies | `SEEDS` |
| `baseline.py` | The one-prompt monolith | `run_baseline`, `render_workbook` |
| `scoring.py`, `evaluate.py`, `rescore.py` | Per-seed hit rules; quote classification; evaluation loop with resume; re-scoring | `score_findings`, `classify_quote` |
| `bias_probe.py` | Counterfactual probe (prompt-hash invariance and leak variants) | script |
| `tokens_ledger.py`, `estimate.py` | `tokens.csv` from traces; energy, carbon and cost with named assumptions | scripts |

## Decisions behind the design

See `artifacts/decision_log.md` (alternatives rejected, with evidence) and `artifacts/pre_mortem.md` (how it could fail, with binding clauses).
