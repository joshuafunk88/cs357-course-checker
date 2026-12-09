"""Energy, carbon and dollar estimate from tokens.csv. Every constant below has a name and a source; change them here, not in the output.

python3 estimate.py tokens.csv [--watts 150] [--out estimate.md] [--quality pipeline=33/33 --quality baseline=13/33]
"""
import csv, sys, argparse, collections

# ---- ASSUMPTIONS (each is one multiplication; edit these and re-run) -------------------------------------------------------------
WATTS = 150            # ASSUMPTION, NOT MEASURED: average draw of the machine while the model runs. Replace with a wall-meter or
                       # nvidia-smi/powermetrics reading under load; the sensitivity table below shows how much it matters.
GRID_G_PER_KWH = 270.8 # SOURCE: EPA eGRID2023, subregion RFCE (RFC East, which covers eastern Pennsylvania), total output emission rate
                       # 597.0 lb CO2e/MWh x 453.592 g/lb / 1000 kWh/MWh = 270.8 g CO2e per kWh. Excludes grid losses (4.2%) and
                       # upstream/embodied emissions of the machine.
PRICE_IN_PER_M = 0.12  # SOURCE: OpenRouter listing for qwen/qwen3-14b (the same model we run locally): $0.12 per million input tokens
PRICE_OUT_PER_M = 0.24 # SOURCE: same listing, $0.24 per million output tokens. Hosted prices are a comparison point, not what we paid:
                       # the local run cost electricity only.
# -----------------------------------------------------------------------------------------------------------------------------------

def load(path):
    rows = list(csv.DictReader(open(path)))
    for r in rows:
        r["split_known"] = r["split_known"] == "1"
        r["in"] = int(r["input_tokens"]) if r["input_tokens"] != "" else None
        r["out"] = int(r["output_tokens"]) if r["output_tokens"] != "" else None
        r["tot"] = int(r["tokens_total"]); r["s"] = float(r["total_s"])
    return rows

def cost(rows):
    """(low, high) dollars. Rows with a known input/output split are exact; a row with only a total is priced all-input (low) and all-output (high)."""
    lo = hi = 0.0
    for r in rows:
        if r["split_known"]: v = r["in"] / 1e6 * PRICE_IN_PER_M + r["out"] / 1e6 * PRICE_OUT_PER_M; lo += v; hi += v
        else: lo += r["tot"] / 1e6 * PRICE_IN_PER_M; hi += r["tot"] / 1e6 * PRICE_OUT_PER_M
    return lo, hi

def totals(rows, watts):
    s = sum(r["s"] for r in rows); kwh = watts * s / 3600 / 1000; lo, hi = cost(rows)
    return dict(calls=len(rows), tokens=sum(r["tot"] for r in rows), seconds=s, kwh=kwh, grams=kwh * GRID_G_PER_KWH, lo=lo, hi=hi,
                exact=all(r["split_known"] for r in rows))

def fmt_cost(t): return f"${t['lo']:.4f}" if abs(t["hi"] - t["lo"]) < 5e-5 else f"${t['lo']:.4f}-{t['hi']:.4f}"

def table(header, body):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in body])

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("tokens"); ap.add_argument("--watts", type=float, default=WATTS)
    ap.add_argument("--out", default="estimate.md"); ap.add_argument("--quality", action="append", default=[]); a = ap.parse_args()
    rows = load(a.tokens); W = a.watts; out = []
    P = lambda s="": out.append(s)
    P(f"# Token, energy, carbon and cost estimate\n\nAssumptions: {W:g} W average draw (assumed, not measured); {GRID_G_PER_KWH} g CO2e/kWh (EPA eGRID2023 RFCE); "
      f"${PRICE_IN_PER_M}/M input and ${PRICE_OUT_PER_M}/M output tokens (OpenRouter qwen3-14b list price, a hosted comparison). Seconds are model time only (idle time and the Python checks are not counted).\n")
    systems = sorted({r["system"] for r in rows})
    P("## Totals by system and run\n")
    body = []
    for sysname in systems:
        for run in sorted({r["run"] for r in rows if r["system"] == sysname}):
            t = totals([r for r in rows if r["system"] == sysname and r["run"] == run], W)
            body.append([sysname, run, t["calls"], f"{t['tokens']:,}", f"{t['seconds']:.0f}", f"{t['kwh']*1000:.2f}", f"{t['grams']:.2f}", fmt_cost(t)])
    P(table(["system", "run", "model calls", "tokens", "seconds", "Wh", "g CO2e", "hosted $"], body)); P()
    P("## Where the tokens go (by agent)\n")
    body = []
    for sysname in systems:
        for ag in sorted({r["agent"] for r in rows if r["system"] == sysname}):
            sub = [r for r in rows if r["system"] == sysname and r["agent"] == ag]; t = totals(sub, W)
            body.append([sysname, ag, t["calls"], f"{t['tokens']:,}", f"{t['tokens']/max(len({r['run'] for r in sub}),1):,.0f}", f"{t['seconds']:.0f}"])
    P(table(["system", "agent", "calls", "tokens (all runs)", "tokens per run", "seconds"], body)); P()
    P("## Cost per workbook (the comparison that matters)\n")
    body = []
    base = [r for r in rows if r["system"] == "baseline"]
    if base:
        n = len(base); t = totals(base, W)
        body.append(["monolith baseline", f"{t['tokens']/n:,.0f}", f"{t['seconds']/n:.0f}", f"{t['kwh']*1000/n:.2f}", f"{t['grams']/n:.3f}", f"${t['lo']/n:.5f}" + ("" if abs(t['hi']-t['lo'])<5e-5 else f"-{t['hi']/n:.5f}"), f"{n} workbooks"])
    real = [r for r in rows if r["system"] == "pipeline" and r["run"] == "real"]
    if real:
        t = totals(real, W)
        body.append(["pipeline (one real workbook, Rules + Reporter)", f"{t['tokens']:,}", f"{t['seconds']:.0f}", f"{t['kwh']*1000:.2f}", f"{t['grams']:.3f}", f"${t['lo']:.5f}", "1 workbook"])
    P(table(["system", "tokens", "seconds", "Wh", "g CO2e", "hosted $", "basis"], body)); P()
    if a.quality:
        q = dict(x.split("=", 1) for x in a.quality)
        P("Quality beside cost (planted errors found, 3 runs): " + "; ".join(f"{k} {v}" for k, v in q.items()) + ".\n")
    P("## Sensitivity to the one unmeasured assumption (power draw)\n")
    body = []
    for w in (50, 150, 300):
        row = [f"{w} W"]
        for sysname in ("baseline",) + (("pipeline",) if real else ()):
            sub = base if sysname == "baseline" else real; t = totals(sub, w); n = len(sub) if sysname == "baseline" else 1
            row.append(f"{t['grams']/n:.3f} g")
        body.append(row)
    P(table(["power draw"] + [f"g CO2e per workbook ({s})" for s in (["baseline"] + (["pipeline"] if real else []))], body)); P()
    P("Reading the numbers: all three conversions are linear, so doubling the power draw doubles the energy and carbon and leaves tokens and dollars unchanged. "
      "Rows whose input/output split was not recorded (older baseline runs) are priced between the all-input and all-output bounds.")
    open(a.out, "w").write("\n".join(out) + "\n"); print("\n".join(out))
