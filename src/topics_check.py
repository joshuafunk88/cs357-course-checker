"""Lettered sections (BIO-350A/B) are not in the chair's catalog sheet, but the catalog PDF lists BIO-350 Selected Topics.
Plain code + retrieval: if the base course exists in the catalog text as 'Selected Topics', replace the high-severity
'not in catalog sheet' finding with a low-severity one that cites the catalog sentence (verified verbatim)."""
import re
from catalog_rag import verify_quote

def resolve_topics(findings, cat, year="2026-27"):
    out = []
    for f in findings:
        m = re.search(r"\(([A-Z/]+)-(\d{3})([A-Z])\)$", f["where"]) if f["check"] == "course_not_in_catalog_sheet" else None
        if not m: out.append(f); continue
        num, letter = m.group(2), m.group(3)
        hit = [c for c in cat.search(f"BIO-{num} selected topics", year=year, dept="BIO", kind="course", number=num, k=3) if "selected topics" in c["title"].lower()]
        if not hit: out.append(f); continue
        c = hit[0]; sent = re.search(r"A course offered[^.]*\.", re.sub(r"\s+", " ", c["text"]))
        quote = sent.group(0) if sent else None
        if not quote or not verify_quote(quote, [c]): out.append(f); continue
        out.append({**f, "check": "topics_section", "severity": "low",
            "message": f'BIO-{num}{letter} is a lettered section of BIO-{num} "{c["title"]}", which the catalog lists; the chair\'s catalog sheet has no BIO-{num} row.',
            "rule": {"rule_id": f"R-BIO-{num}", "kind": "topics_course", "course": f"BIO-{num}", "status": "verified", "quote": quote, "codes": [],
                     "source": {"chunk_id": c["id"], "file": c["source"], "page": c["page"], "year": c["year"]}},
            "workbook": {"sheet": f["where"].split(",")[0], "cell": f["where"], "value": f"BIO-{num}{letter}"}})
    return out
