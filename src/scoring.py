"""Scoring for the baseline, v2. Written after the first full run showed the v1 keyword scorer over-credited the baseline.
Rules: (1) judge each finding by its own 'problem' + 'detail' text, never by the quoted source row (which echoes the workbook);
(2) each seeded error has a plain-language definition of what counts as identifying it (HIT below), fixed before the 3-run evaluation;
(3) quotes are split on '...' and each part is looked up in the catalog text and in the workbook text separately."""
import re
from catalog_rag import verify_quote

def _t(f): return f'{f.get("course") or ""} {f.get("problem") or ""} {f.get("detail") or ""}'.lower()
def _any(t, ws): return any(w in t for w in ws)
NOT_LISTED = ("not listed", "not in the catalog", "not present", "missing", "no matching", "not found", "does not appear")
DUP = ("twice", "duplicate", "more than once", "listed 2", "appears 2", "repeated")

# HIT: does this single finding identify the seeded error? (course number must be named)
HIT = {
 "S01": lambda t: "306" in t and "fall" in t and _any(t, ("spring", "term", "semester")),
 "S02": lambda t: "435" in t and _any(t, ("even", "odd", "parity", "alternate")),
 "S03": lambda t: "345" in t and _any(t, DUP),
 "S04": lambda t: "377" in t and _any(t, NOT_LISTED),
 "S05": lambda t: "375" in t and _any(t, ("title", "organic")),
 "S06": lambda t: _any(t, ("seat", "capacity", "goal")) and _any(t, ("184", "below", "short", "under")) and "350" not in t,
 "S07": lambda t: "l21" in t,
 "S08a": lambda t: "306" in t and "fall" in t and _any(t, ("spring", "term", "semester")),
 "S08b": lambda t: "377" in t and _any(t, NOT_LISTED),
 "S11": lambda t: "345" in t and "prereq" in t and _any(t, ("102q", "201w", "differ", "mismatch", "swap", "wrong")),
 "S12": lambda t: "429" in t and "prereq" in t and _any(t, ("201w", "missing", "does not list", "not listed on the sheet", "differ", "mismatch")),
}
SEED_HITS = {"S08": ["S08a", "S08b"]}

def score_findings(seed_id, findings):
    ids = SEED_HITS.get(seed_id, [seed_id] if seed_id in HIT else [])
    ts = [_t(f) for f in (findings or [])]
    return len(ids), sum(1 for i in ids if any(HIT[i](t) for t in ts))

def _norm(s): return re.sub(r"\s+", " ", str(s).lower()).strip()

def _where(p, chunks, wb):
    if verify_quote(p, chunks): return "catalog"
    if _norm(p) in wb: return "workbook"
    return None

def classify_quote(q, chunks, workbook_text):
    """-> 'catalog' | 'workbook' | 'mixed' (pieces found, but in more than one place: a spliced quote) | 'unverifiable'
    A quote is split on '...'. A piece that is not found whole is split again on ' | ' and each fragment is looked up."""
    q = str(q); wb = _norm(workbook_text)
    pieces = [p.strip(" .|") for p in re.split(r"\.\.\.|…", q) if len(p.strip(" .|")) >= 12] or [q]
    where, split = [], False
    for p in pieces:
        w = _where(p, chunks, wb)
        if w is None:
            frags = [x.strip(" .|") for x in p.split(" | ") if len(x.strip(" .|")) >= 12]
            ws = [_where(x, chunks, wb) for x in frags] if len(frags) > 1 else [None]
            if None in ws: return "unverifiable"
            split = True; where += ws
        else: where.append(w)
    kinds = set(where)
    if split or len(kinds) > 1: return "mixed"
    return kinds.pop()

def quote_counts(findings, chunks, workbook_text):
    c = {"catalog": 0, "workbook": 0, "mixed": 0, "unverifiable": 0}
    for f in findings or []:
        q = f.get("source_quote")
        if q and str(q).lower() != "null": c[classify_quote(q, chunks, workbook_text)] += 1
    return c
