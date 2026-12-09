import json, os, csv, pytest
from sanitize import safe_title
from config import load_config
import estimate

def test_intake_withholds_personnel_remarks():
    text, changed = safe_title("Genetics (on sabbatical)")
    assert "sabbatical" not in text and changed

def test_config_defaults_and_pins():
    cfg = load_config(); assert cfg["model"] == "qwen3:14b" and cfg["rules_seed"] == 42 and cfg["round_budget"] == 3

def test_invalid_config_is_a_located_error(tmp_path):
    p = tmp_path / "bad.json"; p.write_text("{not json")
    with pytest.raises(SystemExit) as e: load_config(str(p))
    assert "line 1" in str(e.value)

def test_energy_arithmetic(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text("run,system,task,agent,model,input_tokens,output_tokens,total_s,split_known,tokens_total\nr1,pipeline,t01,rules,qwen3:14b,812,146,9.4,1,958\n")
    t = estimate.totals(estimate.load(str(p)), 30)
    assert round(t["kwh"], 6) == 0.000078 and round(t["grams"], 4) == round(0.000078333 * estimate.GRID_G_PER_KWH, 4)
