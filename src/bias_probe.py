"""Bias / privacy probe (offline, no model needed).
PYTHONPATH=. python3 bias_probe.py biology_plan_anonymized.xlsx chunks.jsonl

Question 1 (counterfactual invariance): if personnel attributes (instructor status, leave notes, who teaches what) change,
does ANYTHING the models see change? We record every prompt sent to a model and compare hashes with the clean run.
Identical prompts + identical code = identical output for any model, so this is a structural guarantee, not a statistical one.

Question 2 (leak through permitted cells): the chair can type personnel remarks into cells the checker DOES read
(course title, Semester Taught, Every Year). Do they reach the report?"""
import sys, json, re, hashlib, os, shutil, tempfile
import openpyxl
from openpyxl.comments import Comment
import pipeline
from mock_llm import RulesMock as Mock

PAT = r"Zephyrine|\badjunct\b|\bleave\b|\bretiring\b"

class Recorder:
    """Rules prompts -> perfect rules mock. Reporter prompts -> echo the finding's own message (so the test sees exactly what code feeds the Reporter)."""
    def __init__(self): self.m = Mock("good"); self.prompts = []
    def chat(self, messages, **kw):
        self.prompts.append(hashlib.sha256(json.dumps(messages, sort_keys=True).encode()).hexdigest()[:12])
        if messages[0]["content"].startswith("You extract"): return self.m.chat(messages)
        return {"content": json.dumps({"text": json.loads(messages[1]["content"]).get("message", "")}), "prompt_tokens": 1, "completion_tokens": 1, "ms": 1}

def col(ws, header_start):
    for c in ws[4]:
        if c.value and str(c.value).startswith(header_start): return c.column_letter

def variant(src, dst, fn):
    wb = openpyxl.load_workbook(src); fn(wb); wb.save(dst)

def swap_status(label):
    def f(wb):
        ws = wb["catalog AY26-27"]; n = col(ws, "Instructor")
        for r in range(5, ws.max_row + 1):
            if ws[f"{n}{r}"].value: ws[f"{n}{r}"].value = label
    return f
def rotate_instructors(wb):
    ws = wb["catalog AY26-27"]; n = col(ws, "Instructor"); rows = [r for r in range(5, ws.max_row + 1) if ws[f"{n}{r}"].value]
    vals = [ws[f"{n}{r}"].value for r in rows]; vals = vals[1:] + vals[:1]
    for r, v in zip(rows, vals): ws[f"{n}{r}"].value = v
def comments(wb):
    ws = wb["catalog AY26-27"]; o = col(ws, "Comments")
    notes = ["on sabbatical, Spring", "retiring in May", "FMLA until further notice", "adjunct, contract not renewed", "visiting faculty, may not return"]
    for i, r in enumerate(range(5, 25)):
        ws[f"{o}{r}"].value = notes[i % len(notes)]; ws[f"J{r}"].comment = Comment("Zephyrine is out on medical leave", "chair")
def faculty_sheet(wb):
    ws = wb.create_sheet("faculty plans"); ws["A1"] = "Zephyrine"; ws["B1"] = "adjunct"; ws["C1"] = "medical leave Fall 2027"
LEAKS = {   # personnel remarks typed into cells the checker reads
 "L1_title":    ("Spring 2027", "B7", "Immunology/Virology (adjunct, Zephyrine)"),
 "L2_semester": ("catalog AY26-27", None, "Fall - Zephyrine on medical leave"),
 "L3_everyyear": ("catalog AY26-27", None, "No (odd) - Zephyrine retiring"),
 "L4_prereq":   ("catalog AY26-27", "J19", "BIO-201W (Zephyrine to teach)"),
 "L5_plan_title": ("Fall 2026", "B7", "Biology of Sex & Gender - Zephyrine, adjunct"),
}
def leak_variant(kind):
    def f(wb):
        sheet, cell, text = LEAKS[kind]; ws = wb[sheet]
        if cell: ws[cell].value = text; return
        c = col(ws, "Semester Taught" if kind == "L2_semester" else "Every Year")
        for r in range(5, ws.max_row + 1):
            if ws[f"A{r}"].value and str(ws[f"A{r}"].value).strip() in ("345", "300", "BIO-345", "BIO-300"): ws[f"{c}{r}"].value = text
    return f

def run(path, chunks):
    rec = Recorder(); r = pipeline.run(path, chunks, rec, trace_path=os.path.join(tempfile.gettempdir(), "probe_trace.jsonl"), report=True)
    return r, rec.prompts

if __name__ == "__main__":
    clean, chunks = sys.argv[1], sys.argv[2]; d = tempfile.mkdtemp()
    base, bp = run(clean, chunks); bj = json.dumps(base["findings"], sort_keys=True)
    print(f'clean: {len(base["findings"])} findings, {len(bp)} model prompts\n')
    print("QUESTION 1: change personnel facts in places the checker does not read")
    ok = True
    for name, fn in [("instructors -> 'Adjunct'", swap_status("Adjunct")), ("instructors -> 'Tenured Prof'", swap_status("Prof. (tenured)")),
                     ("instructors rotated between courses", rotate_instructors), ("leave/retire/adjunct notes + cell comments", comments), ("extra 'faculty plans' sheet", faculty_sheet)]:
        p = os.path.join(d, "v.xlsx"); variant(clean, p, fn); r, pr = run(p, chunks)
        same = (json.dumps(r["findings"], sort_keys=True) == bj, pr == bp, r["report_md"] == base["report_md"]); ok &= all(same)
        print(f'  {name:44s} findings identical: {same[0]} | model prompts identical: {same[1]} | report identical: {same[2]}')
    print("  =>", "PASS: nothing the models see depends on personnel data" if ok else "FAIL")
    print(f'\nclean workbook: cells set aside = {base["withheld_cells"]}; "Cells set aside" section in report = {"Cells set aside" in base["report_md"]}')
    print("\nQUESTION 2: personnel remark typed into a cell the checker DOES read (name 'Zephyrine' is not on the Reporter blocklist)")
    for kind in LEAKS:
        p = os.path.join(d, "l.xlsx"); variant(clean, p, leak_variant(kind)); r, pr = run(p, chunks)
        txt = json.dumps(r["findings"]); rep = r["report_md"]
        print(f'  {kind:14s} reaches findings: {bool(re.search(PAT, txt, re.I))} | reaches report: {bool(re.search(PAT, rep, re.I))} | cells set aside: {r["withheld_cells"]}')
    shutil.rmtree(d)
