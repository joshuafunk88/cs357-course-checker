"""End-to-end (Sprint-1 scope): workbook -> deterministic checks -> Rules stage (retrieval + verified quotes, loop) -> prerequisite check -> findings.
Reporter stage is not built yet. Usage:  PYTHONPATH=. python3 pipeline.py workbook.xlsx chunks.jsonl [--mock]
"""
import sys, json
from parse_workbook import parse_workbook
from run_checks import run_checks
from catalog_rag import Catalog
from prereq_check import prereq_findings
from trace import Tracer, summarize
from schemas import valid_finding
from reporter import build_report
from topics_check import resolve_topics
from prereq_check import load_assumed
from config import load_config

def run(workbook, chunks, llm, trace_path="trace.jsonl", report=True, run_id=None, task=None):
    parsed = parse_workbook(workbook); tr = Tracer(trace_path, run_id=run_id, task=task)
    det, inv = run_checks(parsed)
    cat = Catalog(chunks)
    cfg = load_config()
    pre, rules, notes = prereq_findings(parsed, cat, llm, tr, year=cfg["academic_year"], assumed=load_assumed(cfg["assumed_prereqs_file"]))
    allf = resolve_topics(det, cat) + pre
    bad = [f["id"] for f in allf if not valid_finding(f)]
    if report: report_md, items = build_report(allf, llm, tr, notes, parsed["withheld"])
    else: report_md, items = "", []
    tr.log(event="run_end", findings=len(allf), invalid=bad, fallbacks=sum(1 for i in items if i["worded_by"] == "fallback")); tr.close()
    return {"findings": allf, "rules": rules, "invariants": inv, "invalid_findings": bad, "usage": summarize(trace_path), "report_md": report_md, "report_items": items, "assumed_notes": notes, "withheld_cells": parsed["withheld"]}

if __name__ == "__main__":
    from llm import OllamaLLM
    wb, ch = sys.argv[1], sys.argv[2]
    res = run(wb, ch, OllamaLLM())
    json.dump(res, open("pipeline_out.json", "w"), indent=1)
    open("report.md", "w").write(res["report_md"])
    print(f'{len(res["findings"])} findings; report.md written; reporter fallbacks: {sum(1 for i in res["report_items"] if i["worded_by"]=="fallback")}; invalid: {res["invalid_findings"]}; usage: {res["usage"]}')
