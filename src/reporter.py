"""Reporter stage: the model words each finding for the chair; code does everything that must be guaranteed.
Model sees ONE finding at a time, only allowlisted fields (never the comments column or faculty sheet).
Code adds the citation line, orders the report, and enforces gates:
  R1 non-empty, <= 70 words      R2 no course code or number that is not in the finding   R3 no blocklisted personnel terms
Loop: failed gate -> specific message back to the model -> up to 3 rounds -> fall back to the deterministic message (never drop a finding).
"""
import json, re
from rules_agent import CODE

BLOCKLIST = re.compile(r"\b(leave|sabbatical|fmla|medical|maternity|sick|retire|fired|tenure[d]?|adjunct|canary|quillfeather)\b", re.I)
SYSTEM = ("You write one short note for a college biology department chair, from one finding produced by a checking program. "
          "Use ONLY the facts in the finding. Do not add courses, numbers, names, causes or advice. Plain language, 1-2 sentences, under 60 words. "
          'Reply with JSON only: {"text": "<your note>"}. Do not include the source; it is added separately.')
SEV = {"high": 0, "medium": 1, "low": 2}

def view(f):
    """The only fields the model may see."""
    v = {"check": f["check"], "severity": f["severity"], "where": f["where"], "message": f["message"], "evidence": f.get("evidence", {})}
    if f.get("rule", {}) and f["rule"].get("status") == "verified": v["catalog_quote"] = f["rule"]["quote"]
    return v

def cite(f):
    r = f.get("rule")
    if r and r.get("status") == "verified": return f'Catalog 2026-27, page {r["source"]["page"]}: "{r["quote"]}"; workbook {f["workbook"]["cell"]} = "{f["workbook"]["value"]}"'
    if f.get("workbook"): return f'Workbook {f["workbook"]["cell"]} = "{f["workbook"]["value"]}"'
    return f'Workbook, {f["where"]}'

def tokens(s):
    return set(c.replace(" ", "") for c in (f"{m.group(1)}-{m.group(2)}" for m in CODE.finditer(s))) | set(re.findall(r"\b\d+\b", s))

def gate(text, f):
    if not isinstance(text, str) or not text.strip(): return False, "R1 failed: the note is empty."
    if len(text.split()) > 70: return False, "R1 failed: the note is too long; use under 60 words."
    allowed = tokens(json.dumps(view(f)))
    extra = sorted(t for t in tokens(text) if t not in allowed)
    if extra: return False, f"R2 failed: {extra} do not appear in the finding. Remove them; use only facts from the finding."
    unsure = re.findall(r"\b[A-Za-z]+\?", f["message"])
    if unsure and not re.search(r"uncertain|unsure|not sure|unclear|\?", text, re.I):
        return False, f"R4 failed: the finding marks {unsure} as uncertain; say so in the note."
    m = BLOCKLIST.search(text)
    if m: return False, f'R3 failed: do not mention "{m.group(0)}".'
    return True, ""

def word_finding(f, llm, tracer, max_rounds=3):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": json.dumps(view(f))}]
    for a in range(1, max_rounds + 1):
        r = llm.chat(msgs, temperature=0.2, seed=7)
        tracer.log(event="model_call", stage="reporter", finding=f["id"], attempt=a, prompt_tokens=r["prompt_tokens"], completion_tokens=r["completion_tokens"], ms=r["ms"], cached=bool(r.get("cached", False)))
        try: text = json.loads(r["content"]).get("text")
        except Exception: text = None
        ok, why = gate(text, f) if text is not None else (False, "reply was not valid JSON with a text field")
        tracer.log(event="gate", stage="reporter", finding=f["id"], attempt=a, passed=ok, reason=why)
        if ok: return text.strip(), "model"
        msgs += [{"role": "assistant", "content": r["content"]}, {"role": "user", "content": why + " Reply with corrected JSON only."}]
    tracer.log(event="fallback", stage="reporter", finding=f["id"])
    return f["message"], "fallback"            # deterministic wording; the finding is never lost

CODE_WORDED = {"expected_not_planned", "catalog_cap_zero", "catalog_frequency_unrecognized", "catalog_number_out_of_range"}   # exact wording from the check
NOT_CHECKED = ["Room and time scheduling", "Who teaches each course", "Prerequisite logic (and/or, permission of instructor); only the list of courses is compared",
               "Rules of the major or minor", "Student enrollment data beyond the seat totals in the workbook"]

def build_report(findings, llm, tracer, notes=(), withheld=()):
    items = []
    for f in sorted(findings, key=lambda x: (SEV[x["severity"]], x["id"])):
        if f["check"] in CODE_WORDED: text, how = f["message"], "code"     # exact wording from the check; a model rewrite dropped "the sheet says it runs this term"
        else: text, how = word_finding(f, llm, tracer)
        if f["check"] == "term_mismatch" and "intended" not in text.lower(): text = text.rstrip() + " Please confirm this is intended."   # chair: such mismatches are often deliberate
        items.append({"id": f["id"], "severity": f["severity"], "text": text, "source": cite(f), "worded_by": how})
    assert {i["id"] for i in items} == {f["id"] for f in findings} and len(items) == len(findings)    # coverage gate: nothing dropped or invented
    lines = ["# Draft term plan check", "", "This report lists possible problems for you to review. Nothing in your files was changed.", ""]
    for sev in ("high", "medium", "low"):
        grp = [i for i in items if i["severity"] == sev]
        if not grp: continue
        lines += [f"## {sev.capitalize()} ({len(grp)})", ""]
        for i in grp: lines += [f'**{i["id"]}** {i["text"]}', f'*Source: {i["source"]}*', ""]
    if notes:   # plain code, no model: so the chair can confirm the convention
        lines += ["## Treated as implied (not flagged)", "",
                  "The catalog sheet leaves out the prerequisites below, which the catalog lists. They are treated as implied and are not flagged. Please confirm this is intended.", ""]
        lines += [f'- {n["course"]}: sheet omits {", ".join(n["omitted"])}' for n in notes] + [""]
    if withheld:   # plain code: addresses only, never the cell content
        lines += ["## Cells set aside", "", f'{len(withheld)} cell(s) were trimmed or left out of this report because their text looks like it may contain remarks about people, which this tool does not handle: '
                  + ", ".join(sorted(withheld)) + ". Please check those cells yourself.", ""]
    lines += ["## Not checked in this version", ""] + [f"- {x}" for x in NOT_CHECKED]
    return "\n".join(lines), items
