"""JSONL trace: one line per model call or gate decision, so every run can be audited and token use summed."""
import json, time
class Tracer:
    def __init__(self, path="trace.jsonl", run_id=None, task=None): self.path = path; self.run_id, self.task = run_id, task; self.f = open(path, "a")
    def log(self, **kw):
        kw["ts"] = round(time.time(), 3)
        if self.run_id is not None: kw["run_id"] = self.run_id
        if self.task is not None: kw["task"] = self.task
        self.f.write(json.dumps(kw, default=str) + "\n"); self.f.flush()
    def close(self): self.f.close()
def summarize(path):
    tok_in = tok_out = calls = 0
    for l in open(path):
        r = json.loads(l)
        if r.get("event") == "model_call": calls += 1; tok_in += r.get("prompt_tokens", 0); tok_out += r.get("completion_tokens", 0)
    return {"model_calls": calls, "prompt_tokens": tok_in, "completion_tokens": tok_out}
