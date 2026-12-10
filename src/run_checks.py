"""Deterministic checks (no model). Input: parse_workbook output. Output: findings list.
Each finding: id, check, severity, sheet/cell or row, message, evidence (workbook values only, no comments).
"""
import json, re, sys, difflib
from parse_workbook import parse_workbook
from sanitize import PLACEHOLDER

def tidy(s): return " ".join(str(s).split())

def norm_name(s): return re.sub(r"[^a-z ]", "", s.lower().replace("biology", "bio")).strip()

def run_checks(d):
    F = []
    def add(check, sev, where, msg, **ev): F.append({"id": f"F{len(F)+1:02d}", "check": check, "severity": sev, "where": where, "message": msg, "evidence": ev})
    cat = {}
    for c in d["catalog"]:
        if c["usable"]: cat.setdefault(c["key"], []).append(c)
    for p in d["plans"]:
        label = f'{p["term"]} {p["year"]}'
        for r in p["rows"]:
            hits = cat.get(r["key"], [])
            via_base = False
            if not hits and re.match(r"^\d{3}[A-Z]$", r["key"]):
                hits = cat.get(r["key"][:3], []); via_base = bool(hits)
            where = f'{label}, row {r["row"]} ({r["raw_id"]})'
            if not hits:
                add("course_not_in_catalog_sheet", "high", where, f'{r["raw_id"]} "{r["name"]}" has no matching row (by number) in the catalog sheet.'); continue
            c = hits[0]
            if via_base:
                add("topics_section", "low", where, f'{r["raw_id"]} "{r["name"]}" is a lettered section of {c["raw_number"]} "{c["name"]}"; the title and offering pattern cannot be checked against the catalog sheet.')
                continue
            sim = difflib.SequenceMatcher(None, norm_name(r["name"]), norm_name(c["name"])).ratio()
            if sim < 0.6:
                add("title_mismatch", "high", where, f'Number {r["key"]} is "{r["name"]}" in the plan but "{c["name"]}" in the catalog sheet.', plan_title=r["name"], catalog_title=c["name"], similarity=round(sim, 2))
            if set(r["depts"]) != set(c["depts"]) | set(x.strip() for x in str(c["cross"] or "").replace("NEURO", "NEUR").split("/") if x.strip()) and not (set(r["depts"]) <= set(c["depts"]) | set(str(c["cross"] or "").replace("NEURO", "NEUR").split("/"))):
                add("crosslist_mismatch", "medium", where, f'Plan lists {"/".join(r["depts"])}; catalog sheet lists {"/".join(c["depts"])} cross-listed with {c["cross"]}.')
            # term check against the chair's own sheet (catalog PDF does not state terms)
            if c["semester"] and c["semester"] != p["term"]:
                add("term_mismatch", "medium", where, f'Planned for {label}, but the catalog sheet says {c["semester"]}{"?" if c["semester_unsure"] else ""} (Every Year: {tidy(c["every_year_raw"])!r}).', sheet_semester=c["semester"])
            elif c["semester"] is None:
                add("term_unknown", "low", where, f'Catalog sheet gives no Semester Taught for {r["raw_id"]}.')
            if c["every_year"] == "alternate":
                want = "odd" if p["year"] % 2 else "even"
                if c["parity"] != want:
                    add("parity_mismatch", "high", where, f'Catalog sheet says offered in {c["parity"]} years only; {label} is an {want} year (assumes parity means the calendar year of the term).', sheet_parity=c["parity"])
            elif c["every_year"] == "uncertain":
                add("parity_uncertain", "low", where, f'Catalog sheet frequency for {r["raw_id"]} is uncertain ({tidy(c["every_year_raw"])!r}); needs the chair\'s decision.')
            elif c["every_year"] == "no":
                add("not_every_year", "low", where, f'Catalog sheet says {r["raw_id"]} is not offered every year, with no odd/even pattern given.')
        # duplicate keys inside a plan
        seen = {}
        for r in p["rows"]: seen.setdefault(r["key"], []).append(r)
        for k, rs in seen.items():
            if len(rs) > 1: add("duplicate_number", "high", label, f'Number {k} appears {len(rs)} times: ' + "; ".join(x["raw_id"] for x in rs))
        # seat totals: recompute and compare with the sheet's own formula range and goal
        for cell, f in p["capacity_formulas"].items():
            m = re.match(r"=SUM\(([A-Z]+)(\d+):([A-Z]+)(\d+)\)", f["formula"])
            if m:
                lo, hi = int(m.group(2)), int(m.group(4))
                outside = [x for x in p["rows"] if not (lo <= x["row"] <= hi) and isinstance(x["capacity"], (int, float)) and x["capacity"]]
                if outside:
                    add("seat_total_range", "low", f"{label}, {cell}", f'Formula {f["formula"]} = {f["value"]} skips rows with capacity: ' + ", ".join(f'{x["raw_id"]} ({x["capacity"]})' for x in outside) + ".")
        if p["goal"] and p["capacity_formulas"]:
            tot = list(p["capacity_formulas"].values())[0]["value"]
            if isinstance(tot, (int, float)) and tot < p["goal"]["value"]:
                add("seat_goal", "medium", f'{label}, {p["goal"]["cell"]}', f'Upper-level seat total is {tot}, below the goal of {p["goal"]["value"]} by {p["goal"]["value"] - tot}.', total=tot, goal=p["goal"]["value"])
    seen_i = set()
    for i in d["issues"]:
        # only a formula that is a bare pointer to an empty cell (e.g. =L17); blank enrollment cells are normal
        if not re.fullmatch(r"=[A-Z]{1,2}\d{1,3}", i["formula"]) or (i["sheet"], i["cell"]) in seen_i: continue
        seen_i.add((i["sheet"], i["cell"]))
        add("formula_empty_reference", "medium", f'{i["sheet"]}!{i["cell"]}', f'Formula {i["formula"]} points at empty cell {i["empty_ref"]}, so the cell shows 0.')
    # same number, different title in different terms
    by = {}
    for p in d["plans"]:
        for r in p["rows"]: by.setdefault(r["key"], []).append((f'{p["term"]} {p["year"]}', r["name"]))
    for k, v in by.items():
        if len(v) > 1 and any(difflib.SequenceMatcher(None, norm_name(v[0][1]), norm_name(n)).ratio() < 0.6 for _, n in v[1:]):
            add("number_reused", "medium", "plans", f'Number {k} is used for different courses: ' + "; ".join(f'{t}: "{n}"' for t, n in v))
    # expected offerings: courses the chair's sheet says run in a term (every year, or this year's odd/even) but that no plan sheet contains.
    # Courses planned in a different term are skipped here (the term check already reports them). Uncertain entries are skipped.
    planned = {r["key"] for p in d["plans"] for r in p["rows"]} | {r["key"][:3] for p in d["plans"] for r in p["rows"]}
    for p in d["plans"]:
        label = f'{p["term"]} {p["year"]}'; parity = "odd" if p["year"] % 2 else "even"; missing = []
        for c in d["catalog"]:
            if not c.get("usable") or c["semester"] != p["term"] or c["semester_unsure"] or c["key"] in planned: continue
            if c["every_year"] == "yes" or (c["every_year"] == "alternate" and c["parity"] == parity): missing.append(f'{"/".join(c["depts"])}-{c["number"]}')
        if missing:
            add("expected_not_planned", "low", f"{label} plan", f'The catalog sheet indicates these courses run in {label}, but they are not in the plan: ' + ", ".join(missing) + ".", courses=missing)
    # checks on the chair's catalog sheet itself (added Dec 9 after the independent hidden-error test). Messages carry the row and course
    # number only, never the raw cell text, so a personnel remark typed into one of these cells cannot reach the report.
    for c in d["catalog"]:
        if not c.get("usable"): continue
        where = f'catalog sheet, row {c["row"]} ({c["raw_number"]})'
        cap = c.get("cap")
        if isinstance(cap, (int, float)) and not isinstance(cap, bool) and cap <= 0:
            add("catalog_cap_zero", "medium", where, f'The catalog sheet gives a typical capacity of {cap:g} for {c["raw_number"]}. Please check whether that is a typo.')
        if c.get("every_year_raw") == PLACEHOLDER:
            add("catalog_frequency_unrecognized", "medium", where, f'The "Every Year" entry for {c["raw_number"]} is not one of the usual values (Yes, No, No (odd), No (even), or a question-marked version). Please check for a typo.')
        n3 = int(c["number"][:3]) if c["number"][:3].isdigit() else None
        if n3 is not None and not 100 <= n3 <= 499:
            add("catalog_number_out_of_range", "medium", where, f'Course number {c["raw_number"]} is outside the 100-499 range used by the other catalog rows. Please check whether the number is a typo.')
    # parsed == checked invariant
    n_parsed = sum(len(p["rows"]) for p in d["plans"])
    return F, {"plan_rows_parsed": n_parsed, "catalog_rows": len(d["catalog"]), "catalog_rows_unusable": [c["raw_number"] for c in d["catalog"] if not c["usable"]]}

if __name__ == "__main__":
    d = parse_workbook(sys.argv[1]); F, inv = run_checks(d)
    json.dump({"findings": F, "invariants": inv}, open("findings.json", "w"), indent=1)
    print(inv)
    for f in F: print(f'{f["id"]} [{f["severity"]}] {f["check"]} | {f["where"]} | {f["message"]}')
