"""Draft term schedule (PROTOTYPE). Plain code: no model decides who teaches what or what is offered.

    python src/planner.py --workbook W.xlsx --terms "Fall 2027,Spring 2028,Fall 2028,Spring 2029" --out plan_out [--load 2]

Stages (all code, each with a typed output):
  1 Demand      what must / may be offered in each term, from the chair's own sheet (Semester Taught, Every Year, odd/even years)
                and the requirement markers she keeps (Department Distribution = Required; program columns marked 'req')
  2 Staffing    assign people with a bipartite matching under a per-person load limit. People are pseudonymous IDs (F01...) while
                planning; initials are put back by code at the very end. Courses with no can-teach data are NOT given a guessed instructor.
  3 Verify      the draft is passed through the same deterministic checker used on the chair's plans (run_checks)
  4 Coverage    horizon-wide: a required course never offered, a prerequisite never offered, a course nobody can teach

Staffing data used: only the 'Instructor(s)' column of the catalog sheet, keeping tokens that look like initials. The comments column and
any faculty sheet are never read. No availability or leave information is used; availability must come from the chair as a plain
per-person yes/no per term (--availability file.json), without reasons. Output contains initials: keep it private.
"""
import re, json, os, sys, argparse, collections, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl
from parse_workbook import parse_workbook, split_id, base_number
from run_checks import run_checks

INITIALS = re.compile(r"^[A-Z]{2,3}$")
NOT_A_PERSON = {"ADJ", "UNC", "TBD", "STF", "STAFF"}        # status labels in that column: mean "needs an instructor", never become a person

def staffing_from_catalog(path):
    """-> ({catalog row: [initials]}, {catalog row: needs_instructor_flag}, requirement markers by row). Reads only: Instructor(s), Department Distribution, program columns."""
    wb = openpyxl.load_workbook(path); ws = next(w for w in wb if w.title.lower().startswith("catalog"))
    inst_col = dist_col = None; prog_cols = {}
    for c in ws[4]:
        h = str(c.value or "").replace("\n", " ").strip()
        if h.lower().startswith("instructor"): inst_col = c.column_letter
        elif h.lower().startswith("department distribution"): dist_col = c.column_letter
        elif h.lower().startswith("comments"): continue                        # never read
        elif c.column >= openpyxl.utils.column_index_from_string("P") and h: prog_cols[c.column_letter] = h
    teach, needs, reqs = {}, {}, {}
    for r in range(5, ws.max_row + 1):
        toks = re.split(r"[\s,;/]+", str(ws[f"{inst_col}{r}"].value or "")) if inst_col else []
        people = sorted({t for t in toks if INITIALS.match(t) and t not in NOT_A_PERSON})
        teach[r] = people; needs[r] = any(t in NOT_A_PERSON for t in toks)
        marks = []
        if dist_col and str(ws[f"{dist_col}{r}"].value or "").strip().lower().startswith("required"): marks.append("Department Distribution: Required")
        for L, h in prog_cols.items():
            if str(ws[f"{L}{r}"].value or "").strip().lower() == "req": marks.append(f"{h}: req")
        reqs[r] = marks
    return teach, needs, reqs

def term_parity(year): return "odd" if year % 2 else "even"

def demand(parsed, reqs, term, year):
    """-> (offer, review). offer: catalog rows the sheet says run in this term. review: rows whose frequency or term the sheet leaves uncertain."""
    offer, review = [], []
    for c in parsed["catalog"]:
        if not c.get("usable"): continue
        must = bool(reqs.get(c["row"]))
        if c["semester"] != term:
            if c["semester"] is None and must: review.append((c, "term not stated in the sheet"))
            continue
        if c["semester_unsure"] or c["every_year"] in ("uncertain", "unknown"): review.append((c, "sheet marks the term or frequency uncertain")); continue
        if c["every_year"] == "yes" or (c["every_year"] == "alternate" and c["parity"] == term_parity(year)): offer.append(c)
    return offer, review

def match(courses, teach, load, avail):
    """Bipartite b-matching (augmenting paths). courses: list of catalog rows; teach: row -> people. Deterministic: fewest options first."""
    cap = collections.Counter(); owner = {}                                    # owner: course row -> person
    def options(c): return [p for p in teach.get(c["row"], []) if avail.get(p, True) is not False]
    def try_assign(c, seen):
        for p in options(c):
            if p in seen: continue
            seen.add(p)
            if sum(1 for o in owner.values() if o == p) < load: owner[c["row"]] = p; return True
            for other in [k for k, o in owner.items() if o == p]:              # try to move one of p's current courses elsewhere
                oc = next(x for x in courses if x["row"] == other); del owner[other]
                if try_assign(oc, seen): owner[c["row"]] = p; return True
                owner[other] = p
        return False
    for c in sorted(courses, key=lambda c: (len(options(c)), c["row"])):
        if options(c): try_assign(c, set())
    return owner

def plan_term(parsed, teach, needs, reqs, term, year, load, avail, ids):
    offer, review = demand(parsed, reqs, term, year)
    owner = match(offer, {r: [ids[p] for p in ps] for r, ps in teach.items()}, load, {ids.get(k): v for k, v in avail.items()})
    rows = []
    for c in offer:
        who = owner.get(c["row"]); flags = []
        if "BIO" not in c["depts"]: flags.append("outside the BIO prefix: confirm the department plans it")
        if who is None: flags.append("no instructor with capacity" if teach.get(c["row"]) else "no can-teach data in the sheet" + (" (marked adjunct/unconfirmed)" if needs.get(c["row"]) else ""))
        if reqs.get(c["row"]): flags.append("required for: " + "; ".join(reqs[c["row"]]))
        rows.append({"id": "/".join(c["depts"]) + "-" + c["number"], "key": c["key"], "title": c["name"], "instructor": who, "capacity": c["cap"] if isinstance(c["cap"], (int, float)) else None, "flags": flags})
    return {"term": term, "year": year, "rows": rows, "review": [(f'{"/".join(c["depts"])}-{c["number"]}', why) for c, why in review]}

def verify(parsed, plan):
    """Run the chair-plan checker on the draft. Draft rows become a plan sheet; any finding means the planner and the checker disagree."""
    p = copy.deepcopy(parsed); p["issues"] = []                       # formula problems in the chair's sheet are not about the draft
    rows = []
    for i, r in enumerate(plan["rows"], 2):
        depts, num = split_id(r["id"])
        rows.append({"row": i, "raw_id": r["id"], "depts": depts, "number": num, "key": base_number(num), "name": r["title"], "capacity": r["capacity"]})
    p["plans"] = [{"term": plan["term"], "year": plan["year"], "rows": rows, "capacity_formulas": {}, "goal": None}]
    findings, _ = run_checks(p)
    return [f for f in findings if f["check"] not in ("seat_goal", "seat_total_range")]

def coverage(plans, parsed, reqs, assumed=("101", "102")):
    offered = collections.defaultdict(list)
    for pl in plans:
        for r in pl["rows"]: offered[r["key"]].append(f'{pl["term"]} {pl["year"]}')
    gaps = []; known_depts = {d for c in parsed["catalog"] if c.get("usable") for d in c["depts"]}
    for c in parsed["catalog"]:
        if not c.get("usable"): continue
        label = "/".join(c["depts"]) + "-" + c["number"]
        if reqs.get(c["row"]) and c["key"] not in offered: gaps.append((label, "required course not offered in the horizon", "; ".join(reqs[c["row"]])))
        for dept, pre in re.findall(r"\b([A-Z]{2,5})[- ]?(\d{3}[A-Z]?)(?!\d|-?\s*level)", str(c.get("prereq") or "")):
            if dept in known_depts and c["key"] in offered and pre[:3] not in assumed and base_number(pre) not in offered:   # other departments' courses are not ours to schedule
                gaps.append((label, f"prerequisite {dept}-{pre} not offered in the horizon", ""))
    return gaps

def render(plans, gaps, ver, ids_back, load):
    out = ["# Draft schedule (prototype)", "", "A first draft built by code from the chair's own sheet. It is a starting point for the chair, not a decision. Instructors are those the sheet lists for each course; nobody is assigned from guesswork, and no availability or leave information was used.", "",
           f"Assumption to confirm: at most {load} courses per person per term (replace with each person's real load).", ""]
    for pl in plans:
        out += [f'## {pl["term"]} {pl["year"]}', "", "| Course | Title | Instructor | Capacity | Notes |", "|---|---|---|---|---|"]
        for r in sorted(pl["rows"], key=lambda r: r["id"]):
            out.append(f'| {r["id"]} | {r["title"]} | {ids_back.get(r["instructor"], "needs instructor")} | {r["capacity"] if r["capacity"] is not None else ""} | {"; ".join(r["flags"])} |')
        if pl["review"]:
            out += ["", "Not scheduled because the sheet is unclear: " + ", ".join(f"{c} ({w})" for c, w in pl["review"]) + "."]
        out.append("")
    out += ["## Needs attention (horizon-wide)", ""] + ([f"- {a}: {b}" + (f" ({c})" if c else "") for a, b, c in gaps] or ["- none found"]) + [""]
    out += ["## Verification", "", f"The draft was passed through the same checker used on the chair's plans: {len(ver)} finding(s)." + ("" if not ver else " " + "; ".join(f'{f["check"]}: {f["message"]}' for f in ver)), ""]
    return "\n".join(out)

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workbook", required=True); ap.add_argument("--terms", required=True); ap.add_argument("--out", default="plan_out")
    ap.add_argument("--load", type=int, default=2, help="ASSUMPTION: max courses per person per term"); ap.add_argument("--availability", default=None, help="json {initials: {\"Fall 2027\": true/false}}, no reasons")
    a = ap.parse_args(argv)
    if not os.path.exists(a.workbook): print(f"error: workbook not found: {a.workbook}", file=sys.stderr); return 2
    parsed = parse_workbook(a.workbook); teach, needs, reqs = staffing_from_catalog(a.workbook)
    people = sorted({p for ps in teach.values() for p in ps}); ids = {p: f"F{i:02d}" for i, p in enumerate(people, 1)}; back = {v: k for k, v in ids.items()}
    av = json.load(open(a.availability)) if a.availability else {}
    plans, ver_all = [], []
    for t in a.terms.split(","):
        term, year = t.split(); year = int(year)
        avail = {p: v.get(t) for p, v in av.items() if v.get(t) is not None}
        pl = plan_term(parsed, teach, needs, reqs, term, year, a.load, avail, ids); plans.append(pl); ver_all += verify(parsed, pl)
    gaps = coverage(plans, parsed, reqs)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "draft_schedule.md"), "w").write(render(plans, gaps, ver_all, back, a.load))
    json.dump({"plans": plans, "gaps": gaps, "verification_findings": len(ver_all)}, open(os.path.join(a.out, "draft_schedule.json"), "w"), indent=1)
    n = sum(len(p["rows"]) for p in plans); un = sum(1 for p in plans for r in p["rows"] if r["instructor"] is None)
    print(f"{len(plans)} terms, {n} course offerings, {un} without an instructor, {len(gaps)} horizon gaps, {len(ver_all)} verification findings -> {a.out}/draft_schedule.md")
    return 0

if __name__ == "__main__": sys.exit(main())
