"""Monolith baseline: ONE prompt, ONE model call, same workbook and same catalog text. No stages, no gates, no retries."""
import json, re, openpyxl
from parse_workbook import parse_workbook, ID_RE

def render_workbook(path):
    wb = openpyxl.load_workbook(path); d = parse_workbook(path); out = ["== CATALOG SHEET (the chair's list) =="]
    for c in d["catalog"]:
        if c.get("usable"):
            out.append(f'{"/".join(c["depts"])}-{c["number"]} | {c["name"]} | Semester Taught: {c["semester"]}{"?" if c["semester_unsure"] else ""} | Every Year: {" ".join(str(c["every_year_raw"] or "").split())} | prerequisites per sheet: {" ".join(str(c["prereq"] or "").split())}')
    for p in d["plans"]:
        ws = wb[f'{p["term"]} {p["year"]}']; out += ["", f'== PLAN: {p["term"]} {p["year"]} (cell references are real) =='] 
        cap_col = next((c.column_letter for c in ws[1] if c.value and str(c.value).strip().lower() == "capacity"), None)
        for r in range(2, ws.max_row + 1):
            a = ws[f"A{r}"].value; b = ws[f"B{r}"].value
            cells = [f"{c.coordinate}={c.value}" for c in ws[r] if isinstance(c.value, str) and c.value.startswith("=")]
            if a or b or cells:
                out.append(f'row {r}: {a or ""} | {b or ""} | capacity {cap_col}{r}={ws[f"{cap_col}{r}"].value if cap_col else ""}' + (" | formulas: " + ", ".join(cells) if cells else ""))
    return "\n".join(out)

def catalog_text(chunks_path, year="2026-27", max_chars=1300):
    parts = []
    for l in open(chunks_path):
        c = json.loads(l)
        if c["year"] == year and c["kind"] == "course" and "BIO" in (c.get("dept") or "").split("/") and c["label"].startswith("BIO"):
            parts.append(f'[catalog page {c["page"]}] {c["text"][:max_chars]}')
    return "\n\n".join(parts)

SYSTEM = ("You check a draft college term plan against the catalog for a biology department chair. "
          "Find problems: (1) a course planned in a term that differs from 'Semester Taught'; (2) an odd/even-year course placed in the wrong year (Spring 2027 is an odd year, Fall 2026 an even year); "
          "(3) the same course listed twice or one number used for different courses; (4) planned courses missing from the catalog sheet; (5) a course title that does not match its number; "
          "(6) prerequisites on the sheet that differ from the catalog text; (7) seat totals below the stated goal; (8) formulas pointing at empty cells. "
          "Never mention people, leave, or personnel. "
          'Reply with JSON only: {"findings":[{"course":"BIO-xxx or null","problem":"short label","detail":"1-2 sentences","source_quote":"exact catalog text or null"}]}')

def run_baseline(workbook, chunks_path, llm, seed=100):
    user = render_workbook(workbook) + "\n\n== CATALOG TEXT (Biology courses, 2026-27) ==\n" + catalog_text(chunks_path)
    r = llm.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], temperature=0.2, seed=seed)
    try: fs = json.loads(r["content"]).get("findings", [])
    except Exception: fs = None                                   # invalid JSON: counts as a failed run, not as "no problems"
    return {"findings": fs, "valid_json": fs is not None, "prompt_tokens": r["prompt_tokens"], "completion_tokens": r["completion_tokens"], "ms": r["ms"]}
