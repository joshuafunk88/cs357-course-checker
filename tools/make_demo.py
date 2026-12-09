"""Builds the SYNTHETIC demo inputs (invented courses, invented numbers, no real people). The real department workbook is never part of this repository.
    python tools/make_demo.py   ->  data/demo/demo_workbook.xlsx, demo_catalog.pdf, demo_chunks.jsonl
"""
import os, sys, subprocess, openpyxl
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "demo"); os.makedirs(D, exist_ok=True)

# --- catalog PDF (the catalog text the Rules stage retrieves from) ---
pages = [["Biology Courses", "",
  "BIO-205. Principles of Imaginary Physiology", "Study of the demonstration body. Prerequisite: BIO-101Q.", "Offered fall of odd-numbered years.", "",
  "BIO-220. Innovation in Demonstration Biology", "A course invented for this demo. Prerequisite: BIO-102Q.", "",
  "BIO-301. Advanced Synthetic Methods", "Prerequisite: BIO-205 and BIO-220.", "",
  "BIO-310. Seminar in Fictional Genetics", "Prerequisite: BIO-301.", "",
  "BIO-420W. Capstone in Demonstration Biology", "Prerequisite: BIO-310 or permission of the instructor."]]
c = canvas.Canvas(os.path.join(D, "demo_catalog.pdf"), pagesize=letter)
for lines in pages:
    y = 740
    for l in lines: c.drawString(72, y, l); y -= 16
    c.showPage()
c.save()
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "catalog_ingest.py"), os.path.join(D, "demo_catalog.pdf"),
                "--year", "2026-27", "--out", os.path.join(D, "demo_chunks.jsonl")], check=True)

# --- workbook (same layout the real chair's workbook uses; every value invented) ---
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "catalog AY26-27"
ws["E1"] = "Demo Biology course list"; ws["F2"] = "updated for AY26-27"
hdr = ["Course Number", "Course Name", "Cross-listing (per catalog)", "Lab section", "Semester Taught", "Every Year", "Typical Cap", None, None, "Pre-requisites (per catalog)", None, None, None, "Instructor(s) - as of AY26-27", "Comments/questions", "NEURO need"]
for i, h in enumerate(hdr, 1):
    if h: ws.cell(4, i, h)
rows = [("205", "Principles of Imaginary Physiology", None, None, "Fall", "No (odd)", 24, "none"),
        ("220", "Innovation in Demonstration Biology", None, None, "Spring", "Yes", 24, "none"),
        ("301", "Advanced Synthetic Methods", None, None, "Fall", "Yes", 20, "BIO-205"),
        ("310", "Seminar in Fictional Genetics", None, None, "Spring", "Yes", 16, "BIO-301"),
        ("420W", "Capstone in Demonstration Biology", None, None, "Spring", "Yes", 16, "BIO-310")]
staff = {"205": "AA BB", "220": "BB", "301": "AA", "310": "CC", "420W": "ADJ"}      # invented initials; ADJ is a status label, not a person
for r, (n, name, cross, lab, sem, ey, cap, pre) in enumerate(rows, 5):
    for col, v in zip("ABCDEFGJ", (n, name, cross, lab, sem, ey, cap, pre)): ws[f"{col}{r}"] = v
    ws[f"N{r}"] = staff[n]; ws[f"O{r}"] = "DEMO-CANARY: ZZ is on leave" if n == "310" else None
    ws[f"P{r}"] = "req" if n in ("301", "310") else None
def plan(title, courses, goal):
    p = wb.create_sheet(title); p["A1"] = None
    for col, h in zip("DEFGHIJKL", ("LAB?", "M/O", "capacity")[:0]): pass
    p["D1"] = "LAB?"; p["E1"] = "capacity"
    r = 2
    for cid, name, cap in courses: p[f"A{r}"] = cid; p[f"B{r}"] = name; p[f"E{r}"] = cap; r += 1
    p[f"D{r}"] = "TOTAL"; p[f"E{r}"] = f"=SUM(E2:E{r-1})"; r += 1
    p[f"D{r}"] = "Seat goal"; p[f"E{r}"] = goal
plan("Fall 2026", [("BIO-205", "Principles of Imaginary Physiology", 24), ("BIO-301", "Advanced Synthetic Methods", 20)], 44)
# planted problems: BIO-220 duplicated; BIO-310 is a Spring course; BIO-999 is not on the course list; seat total (20+24+... ) is below the goal
plan("Spring 2027", [("BIO-220", "Innovation in Demonstration Biology", 24), ("BIO-220", "Innovation in Demonstration Biology", 24), ("BIO-301", "Advanced Synthetic Methods", 20), ("BIO-999", "Special Topics in Nothing", 10)], 100)
f = wb.create_sheet("faculty plans"); f["A1"] = "DEMO-CANARY: Dr. Example is on leave"   # a sheet the intake must never read
wb.save(os.path.join(D, "demo_workbook.xlsx")); print("demo inputs written to", os.path.normpath(D))
