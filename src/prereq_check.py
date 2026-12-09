"""Checker (prerequisite part): compare the workbook's 'Pre-requisites (per catalog)' cell with the verified catalog rule.
The comparison is plain code. The model only helped to find and quote the rule."""
import re, json, os
from rules_agent import get_prereq_rule, codes_in

def sheet_codes(text):
    return sorted({c for c in codes_in(re.sub(r"(?<=[A-Z])\s+(?=\d)", "-", str(text or "")))})

def load_assumed(path=None):
    """Chair-supplied list of prerequisites treated as implied. Missing file -> nothing is assumed."""
    path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "assumed_prereqs.json")
    try: return list(json.load(open(path)).get("assumed", []))
    except (OSError, ValueError): return []

def prereq_findings(parsed, cat, llm, tracer, start_id=1, year="2026-27", assumed=None):
    """Returns (findings, rules, notes). notes = sheet rows that omit only an assumed prerequisite (not flagged, listed once in the report)."""
    assumed = load_assumed() if assumed is None else assumed
    base_of = lambda cs: sorted({re.sub(r"[QWL]+$", "", c) for c in cs})
    assumed_b = set(base_of(assumed))
    out, rules, notes, n = [], [], [], start_id
    for r in parsed["catalog"]:
        if not r.get("usable") or "BIO" not in r["depts"]: continue
        label = f'BIO-{r["number"]}'
        rule = get_prereq_rule(label, r["number"], cat, llm, tracer, year=year); rules.append(rule)
        sheet = sheet_codes(r["prereq"]); cell = f'catalog AY26-27!J{r["row"]}'
        def add(check, sev, msg, **ev):
            nonlocal n; out.append({"id": f"P{n:02d}", "check": check, "severity": sev, "where": f'catalog sheet, row {r["row"]} ({label})',
                "message": msg, "evidence": ev, "rule": rule, "workbook": {"sheet": "catalog AY26-27", "cell": cell, "value": r["prereq"]}}); n += 1
        if rule["status"] == "verified":
            cat_codes = rule["codes"]
            base = lambda cs: sorted({re.sub(r"[QWL]+$", "", c) for c in cs})
            if sheet != cat_codes and base(sheet) == base(cat_codes):
                add("prereq_suffix_differs", "low", f'Sheet lists {sheet} and the catalog says {cat_codes}; same courses, different Q/W suffix.')
            elif sheet != cat_codes and (set(base(cat_codes)) - set(base(sheet))) and (set(base(cat_codes)) - set(base(sheet))) <= assumed_b and not (set(base(sheet)) - set(base(cat_codes))):
                notes.append({"course": label, "row": r["row"], "omitted": sorted(set(cat_codes) - set(sheet)), "rule": rule, "sheet_value": r["prereq"]})
                tracer.log(event="assumed_prereq", course=label, omitted=sorted(set(cat_codes) - set(sheet)))
            elif sheet != cat_codes:
                add("prereq_mismatch", "medium", f'Sheet lists prerequisites {sheet or "none"} but the catalog says {cat_codes or "none"}.',
                    missing_from_sheet=sorted(set(cat_codes) - set(sheet)), extra_in_sheet=sorted(set(sheet) - set(cat_codes)))
        elif sheet and rule.get("reason") == "could_not_verify":
            add("prereq_needs_review", "low", f'Sheet lists prerequisites {sheet}. The catalog has a passage for {label}, but a quote could not be verified automatically; check it by hand.')
        elif sheet:
            add("prereq_unverified", "low", f'Sheet lists prerequisites {sheet} but no prerequisite rule for {label} was found in the catalog text.')
    return out, rules, notes
