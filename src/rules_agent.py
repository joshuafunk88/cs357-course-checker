"""Rules stage: find the prerequisite sentence for one course in the catalog and quote it.
Single job. Loop: model proposes -> gates check -> failure message goes back to the model -> up to MAX_ROUNDS -> else 'no_rule_found'.
Gates (all plain code):  G1 quote appears verbatim in a retrieved chunk   G2 quote states a prerequisite
                         G3 the model's course codes equal the codes found in the quote by regex
"""
import json, re
from catalog_rag import verify_quote
from config import load_config
MAX_ROUNDS = int(load_config()["round_budget"])
CODE = re.compile(r"\b([A-Z]{2,5})(?:/[A-Z]{2,5})*-\s*(\d{3}[A-Z]{0,2})\b")   # tolerates 'BIO-\n 201W' line wraps

def codes_in(text):
    return sorted({f"{m.group(1)}-{m.group(2)}" for m in CODE.finditer(text)})

SYSTEM = ("You extract rules from a college catalog. Use ONLY the passages provided. "
          'Reply with JSON only: {"quote": "<text>", "codes": ["BIO-201W"]}. '
          "The quote must be copied exactly, character for character (keep odd spacing), from one passage, and must be the sentence(s) "
          "stating the course's prerequisites. codes lists every prerequisite course code in the quote (not the course itself, and not courses that must be taken concurrently). "
          'If the passages state no prerequisite, reply {"quote": null, "codes": []}.')

def prereq_codes(quote, course_label):
    """Codes that are prerequisites: drop the course itself and anything after a 'concurrently' clause."""
    q = re.split(r";?\s*must be taken\s+concurrently", quote, flags=re.I)[0]
    return [c for c in codes_in(q) if c != course_label]

def exact_span(quote, text):
    """Return the catalog's own wording for a verified quote (the model may have tidied spacing)."""
    parts = [re.escape(p) for p in re.split(r"\s+", quote.strip()) if p]
    pat = r"\s+".join(parts).replace(r"\-", r"-\s*")
    m = re.search(pat, text, re.I)
    return re.sub(r"\s+", " ", m.group(0)) if m else quote

def gate(out, chunks, course_label=""):
    q, codes = out.get("quote"), out.get("codes")
    if q is None: return None, "model reported no prerequisite"      # handled by caller
    if not isinstance(q, str) or not isinstance(codes, list): return False, "reply must be JSON with a string quote and a list of codes"
    if not verify_quote(q, chunks): return False, "G1 failed: the quote was not found word-for-word in any passage. Copy it exactly, including spacing."
    if "prerequisite" not in q.lower(): return False, "G2 failed: the quote does not state a prerequisite. Quote the sentence that begins 'Prerequisite'."
    want = prereq_codes(q, course_label); got = sorted({c.replace(" ", "") for c in codes})
    if got != want: return False, f"G3 failed: your codes {got} do not match the course codes in your quote {want}."
    return True, ""

def get_prereq_rule(course_label, number, cat, llm, tracer, year="2026-27", max_rounds=MAX_ROUNDS):
    """course_label like 'BIO-305' (as the workbook writes it); number like '305'."""
    chunks = cat.search(f"{course_label} prerequisite", year=year, dept="BIO", kind="course", number=number, k=4)
    rid = f"R-{course_label}"
    nrule = {"rule_id": rid, "kind": "prerequisite", "course": course_label, "status": "no_rule_found", "reason": "not_in_catalog", "quote": None, "codes": [], "source": None}
    primary = [c for c in chunks if c["label"].startswith("BIO")]
    chunks = primary or chunks                                         # cross-list duplicates (e.g. ENVS/BIO-330) repeat the same text
    if not chunks:
        tracer.log(event="gate", stage="rules", course=course_label, result="no_chunks"); return nrule
    passages = "\n\n".join(f"[passage {i+1}]\n{c['text']}" for i, c in enumerate(chunks))
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"Course: {course_label}\n\n{passages}"}]
    for attempt in range(1, max_rounds + 1):
        r = llm.chat(msgs)
        tracer.log(event="model_call", stage="rules", course=course_label, attempt=attempt, prompt_tokens=r["prompt_tokens"], completion_tokens=r["completion_tokens"], ms=r["ms"], cached=bool(r.get("cached", False)))
        try: out = json.loads(r["content"])
        except Exception: out = {}; ok, why = False, "reply was not valid JSON"
        else: ok, why = gate(out, chunks, course_label)
        tracer.log(event="gate", stage="rules", course=course_label, attempt=attempt, passed=ok, reason=why)
        if ok is None: return {**nrule, "reason": "model_found_none"}   # model says the passages state no prerequisite
        if ok:
            src = next(c for c in chunks if verify_quote(out["quote"], [c]))
            return {**{k: v for k, v in nrule.items() if k != "reason"}, "status": "verified", "quote": exact_span(out["quote"], src["text"]), "codes": prereq_codes(out["quote"], course_label),
                    "source": {"chunk_id": src["id"], "file": src["source"], "page": src["page"], "year": src["year"]}}
        msgs += [{"role": "assistant", "content": r["content"]}, {"role": "user", "content": why + " Reply with corrected JSON only."}]
    return {**nrule, "reason": "could_not_verify"}                     # budget spent: fail closed, but a rule may exist
