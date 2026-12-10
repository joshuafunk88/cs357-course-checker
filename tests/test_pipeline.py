"""End-to-end and gate tests. They run offline against the synthetic demo workbook with mock models (no Ollama needed)."""
import json, os, pytest
from conftest import DEMO_WB, DEMO_CHUNKS
import cli, pipeline
from mock_llm import MockModel
from catalog_rag import Catalog
from rules_agent import get_prereq_rule
from trace import Tracer

def read(p): return open(p).read()

def test_end_to_end_report(tmp_path):
    assert cli.main(["--workbook", DEMO_WB, "--chunks", DEMO_CHUNKS, "--out", str(tmp_path), "--mock"]) == 0
    rep = read(tmp_path / "report.md")
    assert "Nothing in your files was changed" in rep
    for expected in ("appears 2 times", "BIO-999", "odd years only", "below the goal", "BIO-205", "Treated as implied", "Not checked in this version"):
        assert expected in rep, expected
    assert "BIO-205: sheet omits BIO-101Q" in rep                     # the chair's implied prerequisites are listed, not flagged

def test_personnel_canary_never_reaches_outputs(tmp_path):
    cli.main(["--workbook", DEMO_WB, "--chunks", DEMO_CHUNKS, "--out", str(tmp_path), "--mock"])
    for name in ("report.md", "pipeline_out.json", "trace.jsonl"):
        assert "CANARY" not in read(tmp_path / name) and "on leave" not in read(tmp_path / name).lower()

def test_trace_has_run_id_and_every_model_call(tmp_path):
    cli.main(["--workbook", DEMO_WB, "--chunks", DEMO_CHUNKS, "--out", str(tmp_path), "--mock"])
    rows = [json.loads(l) for l in open(tmp_path / "trace.jsonl")]
    calls = [r for r in rows if r["event"] == "model_call"]
    assert calls and all(r["run_id"].startswith("run-") and "prompt_tokens" in r for r in calls)
    assert rows[-1]["event"] == "run_end"

def test_fabricated_quotes_fail_closed(tmp_path):
    """verify_quote gate: a model that invents a catalog sentence gets no rule through, so no prerequisite finding is produced from it."""
    res = pipeline.run(DEMO_WB, DEMO_CHUNKS, MockModel(rules="fabricate"), trace_path=str(tmp_path / "t.jsonl"))
    assert not [f for f in res["findings"] if f["check"] == "prereq_mismatch"]
    assert "BIO-999Z" not in res["report_md"]

def test_abstains_when_catalog_has_no_evidence(tmp_path):
    """Abstention: asked about a course the catalog does not contain, the Rules stage declines instead of inventing a rule."""
    tr = Tracer(str(tmp_path / "t.jsonl")); rule = get_prereq_rule("BIO-999", "999", Catalog(DEMO_CHUNKS), MockModel(), tr)
    assert rule["status"] != "verified"

@pytest.mark.parametrize("mode", ["addfact", "leak", "garbage"])
def test_reporter_gates_replace_bad_wording(tmp_path, mode):
    res = pipeline.run(DEMO_WB, DEMO_CHUNKS, MockModel(reporter=mode), trace_path=str(tmp_path / "t.jsonl"))
    assert "40 students" not in res["report_md"] and "sabbatical" not in res["report_md"]
    assert len(res["report_items"]) == len(res["findings"])           # every finding still appears, in code-worded form if needed

def test_cli_reports_missing_file_with_location(capsys):
    with pytest.raises(SystemExit) as e: cli.main(["--workbook", "nope.xlsx", "--chunks", DEMO_CHUNKS, "--mock"])
    assert e.value.code == 2 and "nope.xlsx" in capsys.readouterr().err

# ---- planner prototype ----
import planner

def _demo_plan(terms, load=1, tmp=None):
    out = str(tmp); assert planner.main(["--workbook", DEMO_WB, "--terms", terms, "--out", out, "--load", str(load)]) == 0
    return json.load(open(os.path.join(out, "draft_schedule.json"))), read(os.path.join(out, "draft_schedule.md"))

def test_planner_offers_by_sheet_term_and_parity(tmp_path):
    d, _ = _demo_plan("Fall 2027,Spring 2028", tmp=tmp_path)
    fall = {r["id"] for r in d["plans"][0]["rows"]}; spring = {r["id"] for r in d["plans"][1]["rows"]}
    assert fall == {"BIO-205", "BIO-301"}                  # 205 runs in odd years: Fall 2027 is odd
    assert spring == {"BIO-220", "BIO-310", "BIO-420W"}
    d2, _ = _demo_plan("Fall 2028", tmp=tmp_path)
    assert {r["id"] for r in d2["plans"][0]["rows"]} == {"BIO-301"}                 # 2028 is even: 205 is not offered

def test_planner_matching_respects_load_and_options(tmp_path):
    d, _ = _demo_plan("Fall 2027", load=1, tmp=tmp_path)
    who = {r["id"]: r["instructor"] for r in d["plans"][0]["rows"]}
    assert who["BIO-301"] != who["BIO-205"] and None not in who.values()           # 301 can only go to one person; 205 is moved to the other

def test_planner_never_guesses_an_instructor(tmp_path):
    d, md = _demo_plan("Spring 2028", tmp=tmp_path)
    row = next(r for r in d["plans"][0]["rows"] if r["id"] == "BIO-420W")
    assert row["instructor"] is None and any("adjunct/unconfirmed" in f for f in row["flags"]) and "needs instructor" in md

def test_planner_draft_passes_the_chairs_checker(tmp_path):
    d, _ = _demo_plan("Fall 2027,Spring 2028", tmp=tmp_path); assert d["verification_findings"] == 0

def test_planner_flags_required_course_missing_from_horizon(tmp_path):
    d, md = _demo_plan("Fall 2027", tmp=tmp_path)                                  # 310 is a required, Spring-only course
    assert any(g[0] == "BIO-310" and "required" in g[1] for g in d["gaps"])

def test_planner_never_reads_comments_or_faculty_sheet(tmp_path):
    d, md = _demo_plan("Fall 2027,Spring 2028", tmp=tmp_path)
    assert "CANARY" not in md and "CANARY" not in json.dumps(d) and "on leave" not in md.lower()

import planner_eval
from parse_workbook import parse_workbook

def test_violation_scorer_catches_each_kind():
    parsed = parse_workbook(DEMO_WB); teach, needs, reqs = planner.staffing_from_catalog(DEMO_WB)
    rows = [{"id": "BIO-301", "instructor": "BB"},      # BB cannot teach 301
            {"id": "BIO-310", "instructor": "CC"},      # Spring course, in a Fall plan
            {"id": "BIO-777", "instructor": None}]      # not in the sheet
    v = planner_eval.violations(rows, parsed, teach, reqs, "Fall", 2027, 1)
    assert v["instructor_not_listed"] == ["BIO-301:BB"] and v["wrong_term_or_parity"] == ["BIO-310"] and v["invented_course"] == ["BIO-777"] and v["missing_course"] == ["205"]

def test_code_planner_has_no_violations(tmp_path):
    d, _ = _demo_plan("Fall 2027", tmp=tmp_path)
    parsed = parse_workbook(DEMO_WB); teach, needs, reqs = planner.staffing_from_catalog(DEMO_WB)
    back = {}; people = sorted({p for ps in teach.values() for p in ps}); back = {f"F{i:02d}": p for i, p in enumerate(people, 1)}
    rows = [{"id": r["id"], "instructor": back.get(r["instructor"])} for r in d["plans"][0]["rows"]]
    assert all(not x for x in planner_eval.violations(rows, parsed, teach, reqs, "Fall", 2027, 1).values())

def test_planner_probe_invariance_and_positive_control():
    import subprocess, sys, os
    r = subprocess.run([sys.executable, "src/planner_probe.py", "data/demo/demo_workbook.xlsx", "Fall 2026,Spring 2027"],
                       capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "src"})
    assert r.returncode == 0, r.stdout + r.stderr
    assert "draft identical: True" in r.stdout and "draft changed: True" in r.stdout
