"""Command line entry point. Reads the chair's workbook and the catalog chunks, writes report.md, pipeline_out.json and trace.jsonl.
Never edits the workbook, never contacts anyone.

    python src/cli.py --workbook data/demo/demo_workbook.xlsx --chunks data/demo/demo_chunks.jsonl --out out --mock
    python src/cli.py --workbook my_plan.xlsx --chunks chunks.jsonl --out out          (needs Ollama running the model named in config.json)
"""
import sys, os, json, time, argparse, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import load_config

def fail(msg, code=2): print(f"error: {msg}", file=sys.stderr); sys.exit(code)

def check_model(cfg):
    """Located failure if Ollama is down; warn or stop if the pinned model digest differs from what is installed."""
    try: tags = json.load(urllib.request.urlopen(cfg["host"] + "/api/tags", timeout=10))
    except (urllib.error.URLError, OSError) as e: fail(f"cannot reach Ollama at {cfg['host']} ({e}). Start it with 'ollama serve', or run with --mock to test without a model.")
    have = {m["name"]: m.get("digest", "") for m in tags.get("models", [])}
    if cfg["model"] not in have: fail(f"model '{cfg['model']}' is not installed. Run: ollama pull {cfg['model']}")
    pin = cfg.get("model_digest", "")
    if pin and not have[cfg["model"]].startswith(pin): fail(f"model digest mismatch: config.json pins {pin}, installed is {have[cfg['model']][:12]}. Update the pin deliberately or pull the pinned build.")
    if not pin: print(f"note: model_digest is not pinned in config.json (installed: {have[cfg['model']][:12]}).", file=sys.stderr)

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workbook", required=True); ap.add_argument("--chunks", required=True); ap.add_argument("--out", default="out")
    ap.add_argument("--config", default=None); ap.add_argument("--mock", action="store_true", help="use offline test doubles instead of Ollama"); a = ap.parse_args(argv)
    if a.config: os.environ["CHECKER_CONFIG"] = a.config
    cfg = load_config(a.config)
    for label, p in (("workbook", a.workbook), ("catalog chunks", a.chunks)):
        if not os.path.exists(p): fail(f"{label} file not found: {p}")
    import pipeline
    from llm import OllamaLLM, ConfiguredLLM
    if a.mock:
        from mock_llm import MockModel; llm = MockModel()
    else:
        check_model(cfg); llm = ConfiguredLLM(OllamaLLM(cfg["model"], cfg["host"], cfg["timeout_s"], cfg["num_ctx"]), cfg)
    os.makedirs(a.out, exist_ok=True); run_id = time.strftime("run-%Y%m%d-%H%M%S"); trace = os.path.join(a.out, "trace.jsonl")
    try: res = pipeline.run(a.workbook, a.chunks, llm, trace_path=trace, run_id=run_id, task=os.path.basename(a.workbook))
    except KeyError as e: fail(f"{a.workbook}: expected sheet or column not found: {e}. The workbook needs a 'catalog ...' sheet and 'Fall YYYY' / 'Spring YYYY' plan sheets.")
    except (urllib.error.URLError, TimeoutError) as e: fail(f"model call failed ({e}). Check that Ollama is running, or raise timeout_s in config.json.")
    open(os.path.join(a.out, "report.md"), "w").write(res["report_md"])
    json.dump(res, open(os.path.join(a.out, "pipeline_out.json"), "w"), indent=1, default=str)
    fb = sum(1 for i in res["report_items"] if i["worded_by"] == "fallback")
    print(f'{run_id}: {len(res["findings"])} findings -> {a.out}/report.md | reporter fallbacks: {fb} | invalid findings: {len(res["invalid_findings"])} | usage: {res["usage"]}')
    return 0

if __name__ == "__main__": sys.exit(main())
