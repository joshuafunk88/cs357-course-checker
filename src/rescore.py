"""Re-score a saved eval_results.jsonl with the v2 scorer (no model calls).
PYTHONPATH=. python3 rescore.py eval_results.jsonl clean.xlsx seeded_dir chunks.jsonl"""
import sys, json, collections
from seeds import SEEDS
from baseline import render_workbook
from catalog_rag import Catalog
from scoring import score_findings, quote_counts
res, clean, seeded, chunks = sys.argv[1:5]
ch = Catalog(chunks).chunks; rows = [json.loads(l) for l in open(res) if l.strip()]
last = {}                                    # the file is append-only: if a (run, seed) was run twice, keep the later one
for r in rows: last[(r["system"], r["run"], r["seed"])] = r
rows = list(last.values())
per = collections.defaultdict(lambda: [0, 0]); kinds = collections.Counter(); runs = 0; nf = []
for r in rows:
    if r["system"] != "baseline": continue   # a failed run (findings None) counts as zero hits, never as "no problems"
    sid = r["seed"]; wb = render_workbook(clean if sid == "CLEAN" else f"{seeded}/seed_{sid}.xlsx")
    fs = r["findings"] or []; kinds.update(quote_counts(fs, ch, wb))
    if r["findings"] is not None: nf.append(len(fs))
    if sid == "CLEAN": continue
    e, h = score_findings(sid, r["findings"]); per[sid][0] += h; per[sid][1] += e
e = sum(v[1] for v in per.values()); h = sum(v[0] for v in per.values())
print(f"baseline v2 recall {h}/{e} = {h/max(e,1):.0%}"); print("per seed:", {k: f"{v[0]}/{v[1]}" for k, v in sorted(per.items()) if v[1]})
print("quotes:", sum(kinds.values()), dict(kinds), "| avg findings per workbook", round(sum(nf)/len(nf), 1))
