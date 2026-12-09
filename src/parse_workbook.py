"""Intake: read the chair's workbook (read-only) into plain structures.
Only allowlisted columns are read. Comment columns and the faculty-plans sheet are never read,
so personnel notes cannot reach later stages.

python3 -I parse_workbook.py workbook.xlsx   -> prints a parse summary + writes plan.json
"""
import re, json, sys
import openpyxl
from sanitize import safe_title, safe_frequency, safe_prereq, safe_raw_id
from openpyxl.utils import range_boundaries, get_column_letter

# --- catalog sheet: header text -> field (allowlist) ---
CATALOG_COLS = {"Course Number": "number", "Course Name": "name", "Cross-listing (per catalog)": "cross",
                "Lab section": "lab", "Semester Taught": "semester", "Every Year": "every_year",
                "Typical Cap": "cap", "Pre-requisites (per catalog)": "prereq"}
TERM_RE = re.compile(r"^(Fall|Spring)\s+(\d{4})$")
ID_RE = re.compile(r"^([A-Z]{2,5}(?:/[A-Z]{2,5})*)[- ]?(\d{3}[A-Z]{0,2})$")

def split_id(raw, default_dept="BIO"):
    """'BIO/ENVS-234' -> (['BIO','ENVS'], '234');  '101Q' -> (['BIO'],'101Q');  'BCMB 351' -> (['BCMB'],'351')"""
    raw = str(raw).strip()
    m = ID_RE.match(raw)
    if m: return m.group(1).split("/"), m.group(2)
    m = re.match(r"^(\d{3}[A-Z]{0,2})$", raw)
    if m: return [default_dept], m.group(1)
    return None, raw

def base_number(num):
    """Match key: digits plus any non-Q/W/L letter. 102Q->102, 201W->201, 350A->350A, 350->350"""
    d, suf = num[:3], num[3:]
    return d + ("".join(ch for ch in suf if ch not in "QWL") if suf else "")

def parse_every_year(v):
    if v is None: return ("unknown", None)
    s = str(v).strip().lower()
    if s.startswith("yes?") or "?" in s and "yes" in s: return ("uncertain", None)
    if s.startswith("yes"): return ("yes", None)
    m = re.match(r"no\s*\((odd|even)\)", s)
    if m: return ("alternate", m.group(1))
    if s.startswith("no"): return ("no", None)
    return ("unknown", None)

def parse_semester(v):
    if v is None: return (None, False)
    s = str(v).strip()
    m = re.match(r"^(Fall|Spring)\b", s, re.I)
    return (m.group(1).capitalize() if m else None, "?" in s)

# --- tiny, safe formula evaluator ---
def eval_cell(ws, ref, issues, seen=()):
    c = ws[ref]; v = c.value
    if not (isinstance(v, str) and v.startswith("=")): return v
    if ref in seen: return None
    f = v[1:]
    def rng(m):
        c1, r1, c2, r2 = range_boundaries(m.group(1))
        vals = [eval_cell(ws, f"{get_column_letter(cc)}{rr}", issues, seen + (ref,))
                for rr in range(r1, r2 + 1) for cc in range(c1, c2 + 1)]
        return "(" + "+".join(str(x) for x in vals if isinstance(x, (int, float))) + "+0)"
    f = re.sub(r"SUM\(([A-Z]+\d+:[A-Z]+\d+)\)", rng, f)
    def one(m):
        r = m.group(0); t = eval_cell(ws, r, issues, seen + (ref,))
        if t is None: issues.append({"sheet": ws.title, "cell": ref, "formula": v, "empty_ref": r})
        return str(t if isinstance(t, (int, float)) else 0)
    f = re.sub(r"\b[A-Z]{1,2}\d{1,3}\b", one, f)
    return eval(f, {"__builtins__": {}}) if re.fullmatch(r"[\d+\-*/(). ]+", f) else None

def parse_catalog_sheet(ws, withheld):
    hdr = {}
    for c in ws[4]:
        if isinstance(c.value, str) and c.value.strip() in CATALOG_COLS: hdr[c.column_letter] = CATALOG_COLS[c.value.strip()]
    rows = []
    for r in range(5, ws.max_row + 1):
        raw = ws[f"A{r}"].value
        if raw is None or not isinstance(raw, (str, int)): continue
        rec = {f: ws[f"{col}{r}"].value for col, f in hdr.items()}
        for f, fn, cl in (("name", safe_title, "B"), ("every_year", safe_frequency, "F"), ("prereq", safe_prereq, "J")):   # personnel remarks never pass intake
            col_letter = next((k for k, v in hdr.items() if v == f), cl)
            if rec.get(f) is not None:
                rec[f], ch = fn(rec[f])
                if ch: withheld.append(f"{ws.title}!{col_letter}{r}")
        depts, num = split_id(raw)
        if depts is None or not re.match(r"^\d{3}", num) or "X" in num:
            rows.append({"row": r, "raw_number": safe_raw_id(raw)[0], "usable": False, "name": rec.get("name")}); continue
        sem, sem_unsure = parse_semester(rec.get("semester"))
        ey, parity = parse_every_year(rec.get("every_year"))
        rows.append({"row": r, "raw_number": str(raw), "usable": True, "depts": depts, "number": num, "key": base_number(num),
                     "name": (rec.get("name") or "").strip(), "cross": rec.get("cross"), "semester": sem, "semester_unsure": sem_unsure,
                     "every_year": ey, "parity": parity, "every_year_raw": rec.get("every_year"),
                     "cap": rec.get("cap"), "prereq": rec.get("prereq")})
    return rows

def parse_plan_sheet(ws, term, year, issues, withheld):
    # header row 1: find columns by label
    col = {str(c.value).strip().lower(): c.column_letter for c in ws[1] if c.value}
    cap_col = col.get("capacity")
    rows, formulas = [], {}
    for r in range(2, ws.max_row + 1):
        raw = ws[f"A{r}"].value
        if isinstance(raw, str) and ID_RE.match(raw.strip()):
            depts, num = split_id(raw)
            cap = eval_cell(ws, f"{cap_col}{r}", issues) if cap_col else None
            title, ch = safe_title(ws[f"B{r}"].value)
            if ch: withheld.append(f"{ws.title}!B{r}")
            rows.append({"row": r, "raw_id": raw.strip(), "depts": depts, "number": num, "key": base_number(num),
                         "name": title, "capacity": cap})
        for c in ws[r]:
            if isinstance(c.value, str) and c.value.startswith("=SUM(") and cap_col and c.column_letter == cap_col:
                formulas[c.coordinate] = {"formula": c.value, "value": eval_cell(ws, c.coordinate, issues)}
    goal = None
    for r in range(2, ws.max_row + 1):
        for c in ws[r]:
            if isinstance(c.value, str) and "goal" in c.value.lower() and cap_col:
                g = ws[f"{cap_col}{r}"].value
                if isinstance(g, (int, float)): goal = {"cell": f"{cap_col}{r}", "value": g}
    return {"term": term, "year": year, "rows": rows, "capacity_formulas": formulas, "goal": goal}

def parse_workbook(path):
    wb = openpyxl.load_workbook(path)           # formulas, not cached values; read-only use
    out = {"catalog": [], "plans": [], "issues": [], "sheets_read": [], "sheets_skipped": [], "withheld": []}
    for ws in wb:
        m = TERM_RE.match(ws.title.strip())
        if ws.title.lower().startswith("catalog"):
            out["catalog"] = parse_catalog_sheet(ws, out["withheld"]); out["sheets_read"].append(ws.title)
        elif m:
            out["plans"].append(parse_plan_sheet(ws, m.group(1), int(m.group(2)), out["issues"], out["withheld"])); out["sheets_read"].append(ws.title)
            for row in ws.iter_rows():                      # every formula: flag references to empty cells
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="): eval_cell(ws, c.coordinate, out["issues"])
        else:
            out["sheets_skipped"].append(ws.title)     # e.g. faculty plans: never read
    return out

if __name__ == "__main__":
    d = parse_workbook(sys.argv[1])
    json.dump(d, open("plan.json", "w"), indent=1, default=str)
    print("read:", d["sheets_read"], "| skipped:", d["sheets_skipped"])
    print("catalog rows:", len(d["catalog"]), "usable:", sum(1 for c in d["catalog"] if c["usable"]))
    for p in d["plans"]: print(p["term"], p["year"], "courses:", len(p["rows"]), "goal:", p["goal"])
    print("broken refs:", d["issues"])
