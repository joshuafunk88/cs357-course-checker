"""Intake sanitizer for free text the chair typed into cells the checker DOES read (titles, frequency, prerequisites).
Why: the checker copies some of that text into findings and report lines. If the chair ever types a personnel remark there
("... (adjunct, Dr. X)", "No (odd) - X retiring"), it would be carried into the report. A blocklist cannot know a name,
so the rule is the other way round: text is kept only if it looks like a course title / frequency / prerequisite list;
otherwise it is withheld (replaced by a placeholder) and the cell address is reported WITHOUT its content."""
import re
PERSONNEL = re.compile(r"\b(leave|sabbatical|fmla|medical|maternity|paternity|sick|retir\w*|fired|terminat\w*|resign\w*|tenure[d]?|adjunct|visiting|part-time|contract|hired?|dr|prof|professor)\b\.?", re.I)
PLACEHOLDER = "[withheld]"

def safe_title(s):
    """-> (text, changed). Drops parenthetical/bracketed remarks and anything after ' - ', ' – ' or ';'. Withholds if a personnel word remains or it is long."""
    raw = " ".join(str(s or "").split())
    t = re.sub(r"[\(\[][^\)\]]*[\)\]]?", "", raw)           # (...) and [...]
    t = re.split(r"\s[-–—]\s|;", t)[0].strip(" ,")
    if PERSONNEL.search(t) or len(t.split()) > 10 or re.search(r"[@=]", t): return PLACEHOLDER, True
    return t, t != raw

FREQ = re.compile(r"^(?:\?+|none|(?:yes|no)?\s*\??\s*(?:\(\s*(?:odd|even)\s*\))?\s*\??(?:\s*if no\s*\(\s*(?:odd|even)\s*\))?)$", re.I)
def safe_frequency(s):
    if s is None: return None, False
    raw = " ".join(str(s).split())
    return (raw, False) if FREQ.match(raw) else (PLACEHOLDER, True)

CODE = re.compile(r"^[A-Z]{2,5}(?:/[A-Z]{2,5})*[- ]?\d{3}[A-Z]{0,2}(?:/\d{3}[A-Z]{0,2})*$|^\d{3}[A-Z]{0,2}(?:/\d{3}[A-Z]{0,2})*$|^[A-Z]{2,5}(?:/[A-Z]{2,5})*$")
VOCAB = {"and", "or", "none", "two", "semesters", "semester", "of", "chemistry", "permission", "the", "instructor", "concurrently", "with", "one", "course", "in"}
def safe_prereq(s):
    if s is None: return None, False
    raw = " ".join(str(s).split())
    toks = [t for t in re.split(r"[\s,;]+", raw) if t]
    ok = all(CODE.match(t) or t.lower() in VOCAB or re.fullmatch(r"\d+", t) for t in toks)
    return (raw, False) if ok else (PLACEHOLDER, True)

def safe_raw_id(s):
    raw = " ".join(str(s or "").split())
    return (raw, False) if re.fullmatch(r"[A-Za-z0-9/\- ]{1,20}", raw) else (PLACEHOLDER, True)
