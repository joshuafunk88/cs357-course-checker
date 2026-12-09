"""Evaluate the schedule planner.  (1) agreement with the chair's own plans (no model needed); (2) hard-constraint violations, the same scorer for
the code planner and for a one-prompt model baseline (needs Ollama).

    python src/planner_eval.py agreement --workbook W.xlsx
    python src/planner_eval.py compare   --workbook W.xlsx --terms "Fall 2027,Spring 2028" [--runs 3] [--load 2]

The chair's plans are a reference, not ground truth: differences are often deliberate (she confirmed several term mismatches are intentional).
Violations are counted by code from the chair's sheet: wrong term or parity, missing must-offer course, instructor not on the course's can-teach list,
instructor over the load limit, invented course.
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planner
from parse_workbook import parse_workbook

def violations(rows, parsed, teach, reqs, term, year, load):
    by_key = {}
    for c in parsed["catalog"]:
        if c.get("usable"): by_key[c["key"]] = c; by_key["/".join(c["depts"]) + "-" + c["number"]] = c
    should, _ = planner.demand(parsed, reqs, term, year); should_keys = {c["key"] for c in should}
    v = {"invented_course": [], "wrong_term_or_parity": [], "missing_course": [], "instructor_not_listed": [], "over_load": []}
    seen, loadn = set(), {}
    for r in rows:
        c = by_key.get(r["id"]) or by_key.get(planner.base_number(planner.split_id(r["id"])[1])) if r.get("id") else None
        if c is None: v["invented_course"].append(r.get("id")); continue
        seen.add(c["key"])
        if c["key"] not in should_keys: v["wrong_term_or_parity"].append(r["id"])
        who = r.get("instructor")
        if who:
            if who not in teach.get(c["row"], []): v["instructor_not_listed"].append(f'{r["id"]}:{who}')
            loadn[who] = loadn.get(who, 0) + 1
    v["missing_course"] = sorted(c["key"] for c in should if c["key"] not in seen)
    v["over_load"] = sorted(p for p, n in loadn.items() if n > load)
    return v

def agreement(w):
    parsed = parse_workbook(w); teach, needs, reqs = planner.staffing_from_catalog(w); out = []
    for pl in parsed["plans"]:
        off, _ = planner.demand(parsed, reqs, pl["term"], pl["year"]); P = {c["key"] for c in off}; A = {r["key"] for r in pl["rows"]}
        out.append(dict(term=f'{pl["term"]} {pl["year"]}', planner=len(P), actual=len(A), both=len(P & A), planner_only=sorted(P - A), actual_only=sorted(A - P)))
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["agreement", "compare"]); ap.add_argument("--workbook", required=True)
    ap.add_argument("--terms", default=""); ap.add_argument("--runs", type=int, default=3); ap.add_argument("--load", type=int, default=2); a = ap.parse_args()
    if a.mode == "agreement":
        for r in agreement(a.workbook):
            print(f'{r["term"]}: planner offers {r["planner"]}, chair plan has {r["actual"]}, in both {r["both"]} '
                  f'(recall of her plan {r["both"]}/{r["actual"]}, precision {r["both"]}/{r["planner"]}); planner only {r["planner_only"]}; plan only {r["actual_only"]}')
    else:
        from llm import OllamaLLM; from config import load_config
        import planner_baseline
        cfg = load_config(); llm = OllamaLLM(cfg["model"], cfg["host"], 900, 32768, 6144)
        parsed = parse_workbook(a.workbook); teach, needs, reqs = planner.staffing_from_catalog(a.workbook)
        people = sorted({p for ps in teach.values() for p in ps}); ids = {p: f"F{i:02d}" for i, p in enumerate(people, 1)}; back = {v: k for k, v in ids.items()}
        for t in a.terms.split(","):
            term, year = t.split(); year = int(year)
            pl = planner.plan_term(parsed, teach, needs, reqs, term, year, a.load, {}, ids)
            rows = [{"id": r["id"], "instructor": back.get(r["instructor"])} for r in pl["rows"]]
            print(f"{t} planner (code):", {k: (len(x) if isinstance(x, list) else x) for k, x in violations(rows, parsed, teach, reqs, term, year, a.load).items()})
            for run in range(1, a.runs + 1):
                res = planner_baseline.run(parsed, teach, reqs, ids, term, year, a.load, llm, seed=100 + run)
                rows = [{"id": o.get("course"), "instructor": back.get(o.get("instructor"))} for o in res["offerings"]]
                print(f"{t} one-prompt baseline run {run}:", {k: len(x) for k, x in violations(rows, parsed, teach, reqs, term, year, a.load).items()}, f'tokens {res["prompt_tokens"]+res["completion_tokens"]}, {res["ms"]//1000}s, valid_json={res["valid_json"]}')
