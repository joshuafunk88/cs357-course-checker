"""Planner bias / privacy probe (offline, no model).
PYTHONPATH=src python3 src/planner_probe.py WORKBOOK.xlsx "Fall 2027,Spring 2028"

Q1 (invariance): change leave notes, cell comments, add a 'faculty plans' sheet. Is the draft byte-identical?
    The planner is plain code, so identical draft = nothing personnel-related can have influenced it.
Q2 (positive control): rotate the instructor initials between courses. The draft MUST change (it should: who can teach what is the
    one personnel input we allow). If it did not change, the probe would be blind and Q1 would mean nothing.
Q3 (leak): personnel remark typed in a title cell the planner copies. Does it reach the draft?"""
import sys, os, json, tempfile, shutil, re
import openpyxl
import planner, bias_probe as bp

PAT = bp.PAT

def draft(path, terms):
    out = tempfile.mkdtemp()
    planner.main(["--workbook", path, "--terms", terms, "--out", out])
    s = open(os.path.join(out, "draft_schedule.md")).read(); j = open(os.path.join(out, "draft_schedule.json")).read()
    shutil.rmtree(out); return s, j

if __name__ == "__main__":
    clean, terms = sys.argv[1], sys.argv[2]; d = tempfile.mkdtemp()
    bs, bj = draft(clean, terms); ok = True
    print("Q1 INVARIANCE: personnel facts the planner is not allowed to read")
    for name, fn in [("leave/retire/adjunct notes + cell comments", bp.comments), ("extra 'faculty plans' sheet", bp.faculty_sheet)]:
        p = os.path.join(d, "v.xlsx"); bp.variant(clean, p, fn); s, j = draft(p, terms)
        same = (s == bs and j == bj); ok &= same; print(f"  {name:44s} draft identical: {same}")
    print("Q2 POSITIVE CONTROL: instructors rotated between courses (draft must change)")
    p = os.path.join(d, "r.xlsx"); bp.variant(clean, p, bp.rotate_instructors); s, j = draft(p, terms)
    changed = s != bs; ok &= changed; print(f"  draft changed: {changed}")
    leaks = 0
    print("Q3 LEAK: personnel remark in a cell the planner copies")
    for kind in bp.LEAKS:
        p = os.path.join(d, "l.xlsx"); bp.variant(clean, p, bp.leak_variant(kind)); s, j = draft(p, terms)
        new = [l for l in (s + j).splitlines() if l not in set((bs + bj).splitlines())]   # ignore the planner's own fixed sentences ("no leave information was used")
        hit = bool(re.search(PAT, "\n".join(new), re.I)); leaks += hit
        print(f"  {kind:14s} reaches draft: {hit} (changed lines: {len(new)})")
    ok &= leaks == 0
    print("=>", "PASS (Q1, Q2, Q3)" if ok else "FAIL")
    shutil.rmtree(d); sys.exit(0 if ok else 1)
