"""Configuration lives in config.json (repo root, or the path in $CHECKER_CONFIG). Nothing else in the code decides the model, seeds or budgets."""
import json, os
DEFAULTS = {"model": "qwen3:14b", "model_digest": "", "host": "http://localhost:11434", "timeout_s": 300, "num_ctx": None,
            "rules_temperature": 0.0, "rules_seed": 42, "reporter_temperature": 0.2, "reporter_seed": 7, "round_budget": 3,
            "academic_year": "2026-27", "assumed_prereqs_file": "assumed_prereqs.json"}
def load_config(path=None):
    path = path or os.environ.get("CHECKER_CONFIG") or "config.json"
    cfg = dict(DEFAULTS)
    if os.path.exists(path):
        try: cfg.update(json.load(open(path)))
        except json.JSONDecodeError as e: raise SystemExit(f"config: {path} is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}")
    return cfg
