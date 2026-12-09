"""Handoff formats between stages. Stages pass these as JSON, never chat history."""
RULE_KEYS = {"rule_id", "kind", "course", "status", "quote", "codes", "source"}   # no_rule_found rules also carry "reason": not_in_catalog | model_found_none | could_not_verify
# Rule object (Rules stage output):
#   {"rule_id": "R-BIO-305", "kind": "prerequisite", "course": "BIO-305",
#    "status": "verified" | "no_rule_found",
#    "quote": "<verbatim catalog text>" | None, "codes": ["BIO-101Q", ...],
#    "source": {"chunk_id": "...", "file": "catalog-2026.pdf", "page": 84, "year": "2026-27"} | None}
# Finding object (Checker output): see run_checks.py; rule-backed findings add "rule" (a Rule) and "workbook" {sheet, cell, value}.

def valid_rule(r):
    if not isinstance(r, dict) or not RULE_KEYS <= set(r): return False
    if r["status"] == "verified":
        return bool(r["quote"]) and isinstance(r["codes"], list) and isinstance(r["source"], dict) and {"chunk_id", "file", "page", "year"} <= set(r["source"])
    return r["status"] == "no_rule_found" and r["quote"] is None and r["source"] is None

def valid_finding(f):
    need = {"id", "check", "severity", "where", "message", "evidence"}
    if not need <= set(f): return False
    if f["check"].startswith("prereq") and not valid_rule(f.get("rule")): return False   # rule-backed findings must cite a verified source
    return True
