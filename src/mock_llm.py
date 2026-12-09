"""Offline stand-ins for the model, so the whole pipeline (and CI) runs without Ollama. They are test doubles, not a measure of model quality."""
import json, re
from rules_agent import prereq_codes
ORACLE = re.compile(r"Prerequisites?:.*?(?=\.(?:\s|$))", re.S | re.I)
def oracle_quote(passages):
    for p in passages:
        m = ORACLE.search(p)
        if m: return m.group(0)
    return None
class RulesMock:
    """A model that quotes the first 'Prerequisite' sentence it is shown. mode='fabricate' always invents a quote (to test the verify_quote gate)."""
    def __init__(self, mode="good"): self.mode = mode
    def chat(self, messages, temperature=0, seed=42):
        text = messages[1]["content"]; lab = re.match(r"Course: (\S+)", text).group(1); passages = re.split(r"\[passage \d+\]\n", text)[1:]
        q = oracle_quote(passages)
        if q is None: body = {"quote": None, "codes": []}
        elif self.mode == "fabricate": body = {"quote": "Prerequisite: BIO-999Z.", "codes": ["BIO-999Z"]}
        else: body = {"quote": q, "codes": prereq_codes(q, lab)}
        return {"content": json.dumps(body), "prompt_tokens": 500, "completion_tokens": 40, "ms": 1}
class ReporterMock:
    """mode: good | addfact (invents a number) | leak (adds a personnel remark) | garbage (not JSON). A retry always behaves, except garbage."""
    def __init__(self, mode="good"): self.mode = mode
    def chat(self, messages, temperature=0.2, seed=7):
        v = json.loads(messages[1]["content"]); retry = len(messages) > 2; base = v["message"]
        if self.mode == "good" or (retry and self.mode in ("addfact", "leak")): text = "Please look at this: " + base
        elif self.mode == "addfact": text = base + " This also affects BIO-999 and 40 students."
        elif self.mode == "leak": text = base + " The instructor is on sabbatical."
        else: return {"content": "not json", "prompt_tokens": 100, "completion_tokens": 5, "ms": 1}
        return {"content": json.dumps({"text": text}), "prompt_tokens": 200, "completion_tokens": 30, "ms": 1}
class MockModel:
    """Routes to the right mock by stage, as the real model sees two kinds of prompt."""
    def __init__(self, rules="good", reporter="good"): self.r, self.p = RulesMock(rules), ReporterMock(reporter)
    def chat(self, messages, **kw): return (self.r if messages[0]["content"].startswith("You extract") else self.p).chat(messages, **kw)
