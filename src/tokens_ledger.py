"""Build tokens.csv (one row per model call) from the trace files and the evaluation results.

PYTHONPATH=. python3 tokens_ledger.py --out tokens.csv \
    --trace p1=eval_trace_p1.jsonl --trace p2=eval_trace_p2.jsonl --trace p3=eval_trace_p3.jsonl \
    --trace real=trace.jsonl --results eval_results.jsonl

Columns: run,system,task,agent,model,input_tokens,output_tokens,total_s,split_known
 - pipeline rows come from trace files (event == model_call). New traces carry run_id/task/cached; older traces do not, so:
     * cached replays (the evaluation reuses one Rules answer across workbooks) are NOT spend and are dropped. New traces mark them
       cached=true. Older traces do not, so a call whose (stage, course/finding, attempt, tokens, ms) tuple already appeared earlier in
       the same file is treated as a replay. Real repeats with identical millisecond timings are not expected.
     * older traces are labelled by position: the evaluation runs CLEAN first, then the seeds in seeds.py order, ending each with run_end.
 - baseline rows come from the results file (one model call per workbook). Older result rows hold only a token total, so split_known=0.
"""
import sys, csv, json, argparse, os
from seeds import SEEDS

MODEL = "qwen3:14b"
AGENT = {"rules": "rules", "reporter": "reporter"}

def pipeline_rows(label, path, order):
    rows, seen, block, n_ended = [], set(), [], 0
    for l in open(path):
        if not l.strip(): continue
        r = json.loads(l)
        if r.get("event") == "model_call":
            block.append(r)
        elif r.get("event") == "run_end":
            for c in block:
                run = c.get("run_id") or label
                task = c.get("task") or (order[n_ended] if n_ended < len(order) else f"block{n_ended+1}")
                key = (c.get("stage"), c.get("course") or c.get("finding"), c.get("attempt"), c["prompt_tokens"], c["completion_tokens"], c["ms"])
                if c.get("cached") is True: continue
                if "cached" not in c:                         # older trace: replay detection by identical tuple
                    if key in seen: continue
                    seen.add(key)
                rows.append(dict(run=run, system="pipeline", task=task, agent=AGENT.get(c.get("stage"), c.get("stage")), model=MODEL,
                                 input_tokens=c["prompt_tokens"], output_tokens=c["completion_tokens"], total_s=round(c["ms"] / 1000, 3), split_known=1))
            block = []; n_ended += 1
    return rows

def baseline_rows(path):
    last = {}
    for l in open(path):
        if l.strip():
            r = json.loads(l)
            if r["system"] == "baseline": last[(r["run"], r["seed"])] = r        # last record per (run, seed), as rescore.py does
    rows = []
    for (run, seed), r in sorted(last.items()):
        if r.get("failed"): continue                                           # a timed-out run has no usable measurement
        known = "prompt_tokens" in r
        rows.append(dict(run=f"b{run}", system="baseline", task=seed, agent="monolith", model=MODEL,
                         input_tokens=r["prompt_tokens"] if known else "", output_tokens=r["completion_tokens"] if known else "",
                         total_s=round(r["ms"] / 1000, 3), split_known=1 if known else 0, tokens_total=r["tokens"]))
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="tokens.csv"); ap.add_argument("--trace", action="append", default=[]); ap.add_argument("--results", default="")
    a = ap.parse_args()
    order = ["CLEAN"] + [s["id"] for s in SEEDS]
    rows = []
    for t in a.trace:
        label, path = t.split("=", 1)
        rows += pipeline_rows(label, path, order if label != "real" else ["REAL"])
    if a.results: rows += baseline_rows(a.results)
    cols = ["run", "system", "task", "agent", "model", "input_tokens", "output_tokens", "total_s", "split_known", "tokens_total"]
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        for r in rows:
            r.setdefault("tokens_total", (r["input_tokens"] + r["output_tokens"]) if r["split_known"] else "")
            w.writerow(r)
    print(f"{len(rows)} rows -> {a.out}")
