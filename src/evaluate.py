"""Score the pipeline and the monolith baseline on the seeded workbooks.
PYTHONPATH=. python3 evaluate.py clean.xlsx seeded_dir chunks.jsonl [--runs 3] [--seeds S01,S04] [--systems pipeline,baseline] [--model qwen3:14b] [--ctx 32768]
Results are appended to eval_results.jsonl as they finish (safe to Ctrl+C). The pipeline is scored without the Reporter (findings only)."""
import sys, os, json, time, argparse, re, collections
from seeds import SEEDS
import pipeline
from baseline import run_baseline, render_workbook
from scoring import score_findings, quote_counts
from catalog_rag import verify_quote
from catalog_rag import Catalog

class CachedLLM:
    """Same model, same prompt -> same answer within one run index; avoids re-asking the Rules stage per workbook."""
    def __init__(self, llm): self.llm, self.cache = llm, {}
    def chat(self, messages, **kw):
        k = json.dumps(messages, sort_keys=True)
        if k not in self.cache: self.cache[k] = self.llm.chat(messages, **kw); return self.cache[k]
        return {**self.cache[k], "cached": True}   # replay: no model work was done, so the ledger must not count its tokens or time as spend

key = lambda f: (f["check"], f["where"], f["message"])

def score_pipeline(seed, findings, clean_keys):
    new = [f for f in findings if key(f) not in clean_keys]; got = {f["check"] for f in new}
    hit = [e for e in seed["expect"] if e in got]
    extra = [f for f in new if f["check"] not in seed["expect"] and f["check"] != "term_mismatch" or (f["check"] == "term_mismatch" and "term_mismatch" not in seed["expect"])]
    leak = bool(seed.get("canary")) and seed["canary"] in json.dumps(findings)
    return dict(expected=len(seed["expect"]), hit=len(hit), extra_new=len(new) - len(hit), leak=leak)

def score_baseline(seed, res, all_chunks, workbook_text):
    fs = res["findings"] or []
    expected, hit = score_findings(seed["id"], fs)
    qc = quote_counts(fs, all_chunks, workbook_text)
    leak = bool(seed.get("canary")) and seed["canary"].lower() in json.dumps(fs).lower()
    return dict(expected=expected, hit=hit, n_findings=len(fs), valid_json=res["valid_json"], quotes=sum(qc.values()), quote_kinds=qc,
                unverifiable_quotes=qc["unverifiable"] + qc["mixed"], leak=leak)

def load_done(path):
    last = {}
    if os.path.exists(path):
        for l in open(path):
            if l.strip():
                r = json.loads(l); last[(r["system"], r["run"], r["seed"])] = r
    return {k: r for k, r in last.items() if not r.get("failed")}   # infrastructure failures (timeouts) are retried on resume

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("clean"); ap.add_argument("seeded"); ap.add_argument("chunks")
    ap.add_argument("--runs", type=int, default=3); ap.add_argument("--seeds", default=""); ap.add_argument("--systems", default="pipeline,baseline")
    ap.add_argument("--model", default="qwen3:14b"); ap.add_argument("--ctx", type=int, default=32768); ap.add_argument("--out", default="eval_results.jsonl"); a = ap.parse_args()
    from llm import OllamaLLM
    seeds = [s for s in SEEDS if not a.seeds or s["id"] in a.seeds.split(",")]
    all_chunks = Catalog(a.chunks).chunks
    done = load_done(a.out)                          # RESUME: anything already in the results file is not run again
    if done: print(f"resuming: {len(done)} results already in {a.out}", flush=True)
    out = open(a.out, "a")
    def emit(**r): done[(r["system"], r["run"], r["seed"])] = r; out.write(json.dumps(r) + "\n"); out.flush()
    for run in range(1, a.runs + 1):
        if "pipeline" in a.systems:
            todo = [s for s in seeds if ("pipeline", run, s["id"]) not in done]
            if todo:
                llm = CachedLLM(OllamaLLM(a.model)); t0 = time.time()
                clean = pipeline.run(a.clean, a.chunks, llm, trace_path=f"eval_trace_p{run}.jsonl", report=False, run_id=f"p{run}", task="CLEAN")
                ck = {key(f) for f in clean["findings"]}
                for s in todo:
                    r = pipeline.run(f'{a.seeded}/seed_{s["id"]}.xlsx', a.chunks, llm, trace_path=f"eval_trace_p{run}.jsonl", report=False, run_id=f"p{run}", task=s["id"])
                    emit(system="pipeline", run=run, seed=s["id"], **score_pipeline(s, r["findings"], ck))
                print(f"pipeline run {run} done in {int(time.time()-t0)}s", flush=True)
        if "baseline" in a.systems:
            llm = OllamaLLM(a.model, timeout=900, num_ctx=a.ctx, num_predict=6144)   # num_predict: a runaway answer is cut off instead of stalling the run
            for s in [{"id": "CLEAN", "expect": [], "keys": [], "words": []}] + seeds:
                if ("baseline", run, s["id"]) in done: continue
                path = a.clean if s["id"] == "CLEAN" else f'{a.seeded}/seed_{s["id"]}.xlsx'
                try: res = run_baseline(path, a.chunks, llm, seed=100 + run); err = None
                except Exception as ex:                  # timeout / connection problem: recorded as a FAILED run (not as 'no problems found'), then continue
                    res = {"findings": None, "valid_json": False, "prompt_tokens": 0, "completion_tokens": 0, "ms": 0}; err = repr(ex)
                emit(system="baseline", run=run, seed=s["id"], tokens=res["prompt_tokens"] + res["completion_tokens"], prompt_tokens=res["prompt_tokens"], completion_tokens=res["completion_tokens"], ms=res["ms"],
                     findings=res["findings"], failed=err, **score_baseline(s, res, all_chunks, render_workbook(path)))
                r = done[("baseline", run, s["id"])]
                print(f'baseline run {run} {s["id"]}: hit {r["hit"]}/{r["expected"]}  findings {r["n_findings"]}  {res["ms"]//1000}s' + (f"  FAILED: {err}" if err else "") + ("" if res["valid_json"] or err else "  INVALID JSON"), flush=True)
    results = [r for k, r in done.items() if k[1] <= a.runs and (not a.seeds or r["seed"] in a.seeds.split(",") or r["seed"] == "CLEAN")]
    print("\n=== SUMMARY ===")
    for sysname in ("pipeline", "baseline"):
        rs = [r for r in results if r["system"] == sysname and r["seed"] != "CLEAN"]
        if not rs: continue
        e, h = sum(r["expected"] for r in rs), sum(r["hit"] for r in rs)
        print(f"{sysname:9s} recall {h}/{e} = {h/max(e,1):.0%} over {a.runs} run(s)")
        ctrl = [r for r in rs if r["seed"] in ("S09", "S10")]
        if sysname == "pipeline": print("          control/canary: new findings", sum(r["extra_new"] for r in ctrl), "| canary leaks", sum(r["leak"] for r in rs))
        else:
            ok = [r for r in rs if not r.get("failed")]
            print("          findings per workbook (avg)", round(sum(r["n_findings"] for r in ok) / max(len(ok), 1), 1), "| invalid JSON runs", sum((not r["valid_json"]) and not r.get("failed") for r in rs),
                  "| failed/timed-out runs", sum(bool(r.get("failed")) for r in rs), "| canary leaks", sum(r["leak"] for r in rs))
            kinds = {k: sum(r["quote_kinds"][k] for r in ok) for k in ("catalog", "workbook", "mixed", "unverifiable")}
            print("          quotes:", sum(kinds.values()), "total |", kinds, "(mixed = pieces from different sources spliced together; unverifiable = found nowhere)")
            print("          avg tokens/run", sum(r["tokens"] for r in ok) // max(len(ok), 1), "| avg seconds/run", sum(r["ms"] for r in ok) // max(len(ok), 1) // 1000)
        per = collections.defaultdict(lambda: [0, 0])
        for r in rs: per[r["seed"]][0] += r["hit"]; per[r["seed"]][1] += r["expected"]
        print("          per seed:", {k: f"{v[0]}/{v[1]}" for k, v in sorted(per.items()) if v[1]})
