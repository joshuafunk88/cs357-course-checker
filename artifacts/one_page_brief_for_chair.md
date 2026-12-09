# Course-offering checker: a one-page brief for the department chair

**What it does.** You give it your draft term plan (the Excel workbook) and the catalog. It gives back a short list of *possible* problems to look at, each with where it came from: a cell in your workbook, or a page of the catalog with the exact sentence. It never changes your files and never contacts anyone.

**What it checks today**
- A course planned for a term that your own sheet says it is not offered in, and odd/even-year courses placed in the wrong year.
- Prerequisites on your sheet that differ from the catalog's wording. Courses where the sheet leaves out BIO-101Q or BIO-102Q are listed once, as you told us they are usually implied, so you can confirm.
- The same course number twice, courses missing from your course list, titles that do not match the number.
- Courses your sheet says run this term that are not in the plan.
- Seat totals against your goal, and formulas that point at empty cells.

**What it does not check.** Rooms and times, who teaches what, and prerequisite logic such as "and/or" or "permission of the instructor". Rules of the major and minor. An empty report does not mean the plan is right.

**An example line** (from our invented demo data)
> Number 220 appears 2 times: BIO-220; BIO-220. *Source: Workbook, Spring 2027.*

**How to read it.** Medium and Low are our best guess at what matters; you decide. Term mismatches end with "Please confirm this is intended," because you told us many are deliberate.

**Privacy.** It runs on a laptop with no internet connection to any outside service. It reads only course information. Notes about people, the faculty sheet and comment columns are never read, and if a note about a person is typed into a cell it does read, the cell is hidden and only its address is shown.

**How we know it works.** We planted 10 kinds of mistakes in copies of your sheet. It found all of them, three runs in a row. Asking the same model one big question instead found about four in ten and gave different answers each time. This was our own test, so a teammate is now adding mistakes we have not seen.

**What we need from you.** Tell us which of the flagged items are deliberate so we can keep a list and stop re-flagging them, and tell us whether the "implied prerequisites" list is right.

**What it must not be used for.** Judging, scheduling or assigning people. It is a second pair of eyes on the plan, not a decision-maker.
