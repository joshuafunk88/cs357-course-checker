"""Retrieval + quote verification over chunks.jsonl. Pure Python, no model, no extra packages.

search_catalog(query, year=None, kind=None, course=None, k=5) -> list of chunks (with score)
verify_quote(quote, chunk_ids_or_chunks) -> True only if the quote appears verbatim
                                           (whitespace/case-normalized) in a retrieved chunk.
"""
import json, math, re
from collections import Counter

def _tok(s): return re.findall(r"[a-z0-9]+", s.lower())
def _norm(s):
    s = re.sub(r"\s+", " ", s).strip().lower()
    return re.sub(r"-\s+", "-", s)            # PDF line wraps give "BIO- 201W"; treat as "BIO-201W" in both quote and chunk

class Catalog:
    def __init__(self, path="chunks.jsonl"):
        self.chunks = [json.loads(l) for l in open(path)]
        self.tf = [Counter(_tok(c["label"] + " " + c["title"] + " " + c["text"])) for c in self.chunks]
        df = Counter(t for tf in self.tf for t in tf)
        n = len(self.chunks)
        self.idf = {t: math.log(1 + (n - d + .5) / (d + .5)) for t, d in df.items()}
        self.avg = sum(sum(tf.values()) for tf in self.tf) / max(n, 1)

    def search(self, query, year=None, kind=None, course=None, dept=None, number=None, k=5):
        q = _tok(query); out = []
        for c, tf in zip(self.chunks, self.tf):
            if year and c["year"] != year: continue          # stale-catalog guard
            if kind and c["kind"] != kind: continue
            if number and c["label"].split("-")[-1].upper() != number.upper(): continue   # exact course number, e.g. "205" does not match "205L"
            if dept and dept.upper() not in (c.get("dept") or "").upper().split("/"): continue   # BIO matches BIO and BIO/ENVS
            if course and course.upper().replace(" ", "") not in c["label"].upper().replace(" ", ""): continue
            L = sum(tf.values()); s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f: s += self.idf.get(t, 0) * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * L / self.avg))
            if s > 0: out.append({**c, "score": round(s, 3)})
        return sorted(out, key=lambda x: -x["score"])[:k]

def verify_quote(quote, chunks):
    q = _norm(quote)
    return len(q) >= 15 and any(q in _norm(c["text"]) for c in chunks)
