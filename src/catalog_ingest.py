"""Catalog ingestion: PDF(s) -> chunks.jsonl (one chunk per course entry or requirements block).

Usage: python3 -I catalog_ingest.py --year 2026-27 --out chunks.jsonl file1.pdf [file2.pdf ...]
Pure code, no model. Each chunk keeps exact source text so verify_quote can match it later.
"""
import argparse, json, re, subprocess, sys, hashlib

# Ursinus style: "BIO-220. Innovation in Biology", "BIO/HS-205L. Laboratory ...", "BIO-350A. ..."
COURSE_HEAD = re.compile(r"^\s*([A-Z]{2,4}(?:/[A-Z]{2,4})*-\d{3}[A-Z]{0,2})\.\s+(.+?)\s*$")
SECTION_HEAD = re.compile(r"^\s*(Requirements for|Major in|Minor in|Honors in)\b", re.I)
MAX_CHARS = 1800   # long blocks are split so retrieval returns focused passages

def pdf_pages(path):
    out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    return out.split("\f")

def norm(s):
    return re.sub(r"[ \t]+", " ", s).strip()

def chunk_pages(pages, source, year):
    chunks, cur = [], None
    def flush():
        nonlocal cur
        if cur and "".join(cur["lines"]).strip():
            text = norm("\n".join(cur["lines"]))
            cur["text"] = text
            cur["id"] = hashlib.sha1(f'{source}|{cur["kind"]}|{cur["label"]}|{text[:80]}'.encode()).hexdigest()[:10]
            del cur["lines"]
            chunks.append(cur)
        cur = None
    for pno, page in enumerate(pages, 1):
        for line in page.splitlines():
            m = COURSE_HEAD.match(line)
            if m:
                flush()
                cur = dict(kind="course", label=m.group(1), title=m.group(2), year=year, source=source, page=pno, lines=[line.strip()])
                continue
            if SECTION_HEAD.match(line) and len(line.strip()) < 90 and "...." not in line:
                flush()
                cur = dict(kind="requirements", label=norm(line), title=norm(line), year=year, source=source, page=pno, lines=[line.strip()])
                continue
            if cur is None:
                cur = dict(kind="other", label="preamble", title="", year=year, source=source, page=pno, lines=[])
            cur["lines"].append(line.rstrip())
    flush()
    return finish(chunks)

def split_long(c):
    t = c["text"]
    if len(t) <= MAX_CHARS: return [c]
    parts, buf = [], ""
    for para in re.split(r"\n\s*\n|(?<=\.)\n", t):
        if buf and len(buf) + len(para) > MAX_CHARS:
            parts.append(buf); buf = ""
        buf += (("\n" if buf else "") + para)
        while len(buf) > MAX_CHARS * 1.5:          # one giant paragraph: hard split on a space
            cut = buf.rfind(" ", 0, MAX_CHARS); cut = cut if cut > 0 else MAX_CHARS
            parts.append(buf[:cut]); buf = buf[cut:].lstrip()
    if buf: parts.append(buf)
    out = []
    for i, p in enumerate(parts, 1):
        d = dict(c); d["text"] = p; d["part"] = i; d["parts"] = len(parts)
        d["id"] = hashlib.sha1(f'{c["id"]}|{i}'.encode()).hexdigest()[:10]
        out.append(d)
    return out

def finish(chunks):
    # drop heading-only stubs (e.g. course lists in the core-curriculum appendix)
    chunks = [c for c in chunks if not (c["kind"] == "course" and len(c["text"]) < 60)]
    # department: course prefix; requirements blocks take the department of the next course entry
    nxt = None
    for c in reversed(chunks):
        if c["kind"] == "course": nxt = c["label"].split("-")[0]
        c["dept"] = c["label"].split("-")[0] if c["kind"] == "course" else nxt
    out = []
    for c in chunks: out += split_long(c)
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pdfs", nargs="+"); ap.add_argument("--year", required=True); ap.add_argument("--out", default="chunks.jsonl")
    a = ap.parse_args()
    allc = []
    for p in a.pdfs:
        allc += chunk_pages(pdf_pages(p), p.split("/")[-1], a.year)
    with open(a.out, "w") as f:
        for c in allc: f.write(json.dumps(c) + "\n")
    kinds = {}
    for c in allc: kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    print(f"{len(allc)} chunks -> {a.out}  {kinds}")
