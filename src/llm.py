"""Model access. OllamaLLM talks to a local Ollama (same settings as the lab). Mock models below let the pipeline be tested without one."""
import json, time, urllib.request
class OllamaLLM:
    def __init__(self, model="qwen3:14b", host="http://localhost:11434", timeout=300, num_ctx=None, num_predict=None):
        self.model, self.host, self.timeout, self.num_ctx, self.num_predict = model, host, timeout, num_ctx, num_predict
    def chat(self, messages, temperature=0.0, seed=42):
        body = {"model": self.model, "messages": messages, "stream": False, "think": False, "format": "json",
                "options": {"temperature": temperature, "seed": seed, **({"num_ctx": self.num_ctx} if self.num_ctx else {}), **({"num_predict": self.num_predict} if self.num_predict else {})}}
        req = urllib.request.Request(self.host + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        t = time.time()
        with urllib.request.urlopen(req, timeout=self.timeout) as r: out = json.load(r)
        return {"content": out["message"]["content"], "prompt_tokens": out.get("prompt_eval_count", 0),
                "completion_tokens": out.get("eval_count", 0), "ms": int((time.time() - t) * 1000)}

class ConfiguredLLM:
    """Wraps a model so the temperatures and seeds come from config.json instead of being scattered through the stages.
    Rules prompts start with 'You extract'; everything else is the Reporter."""
    def __init__(self, inner, cfg): self.inner, self.cfg = inner, cfg
    def chat(self, messages, **kw):
        rules = messages[0]["content"].startswith("You extract")
        kw["temperature"] = self.cfg["rules_temperature" if rules else "reporter_temperature"]
        kw["seed"] = self.cfg["rules_seed" if rules else "reporter_seed"]
        return self.inner.chat(messages, **kw)
