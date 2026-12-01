"""A small OpenRouter client for the labelling scripts: JSON replies, retries, and running cost per stage.

Model names may carry a reasoning effort after an @, e.g. "openai/gpt-5-mini@low". It is sent as
OpenRouter's `reasoning.effort`; "@off" turns reasoning off; without one, no reasoning parameter is sent.

Besides chat models it calls two scoring APIs that return a number instead of text:
  decide()  OpenRouter's decisions API (TypeSafe's Jev): P(true) for yes/no questions about one record.
  rerank()  OpenRouter's rerank API (Cohere, Voyage, ...): a relevance score per document for a query.
"""

import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

API = "https://openrouter.ai/api/v1"
DECISIONS_API = "https://openrouter.ai/api/alpha/decisions"


class BudgetExceeded(RuntimeError):
    pass


class OpenRouter:
    def __init__(self, key_file: str | None = None, max_usd: float | None = None, timeout: float = 120):
        key = Path(key_file).expanduser().read_text().strip() if key_file else os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise SystemExit("no OpenRouter key: pass --key-file or set OPENROUTER_API_KEY")
        self.key = key
        self.max_usd = max_usd
        self.timeout = timeout
        self.lock = threading.Lock()
        self.cost = defaultdict(float)       # stage -> USD
        self.calls = defaultdict(int)        # stage -> calls
        self.tokens = defaultdict(lambda: [0, 0])  # stage -> [prompt, completion]
        self.pricing = {}                    # model -> (usd per prompt token, usd per completion token)

    @property
    def total_cost(self) -> float:
        return sum(self.cost.values())

    def check_models(self, models: list[str]) -> dict[str, tuple[float, float]]:
        """Fail early if a model id doesn't exist, and keep prices for cost fallback and estimates."""
        with urllib.request.urlopen(urllib.request.Request(f"{API}/models"), timeout=60) as r:
            listing = {m["id"]: m for m in json.load(r)["data"]}
        missing = []
        for spec in models:
            kind, _, rest = spec.partition(":") if spec.startswith(("jev:", "rerank:")) else ("chat", "", spec)
            model = rest.split("@")[0]
            if model not in listing:
                if kind != "chat":
                    # Rerank and decision models aren't always in the chat listing; the first call will tell.
                    print(f"note: {model} is not in /models; trying it anyway")
                    continue
                missing.append(model)
                continue
            p = listing[model]["pricing"]
            self.pricing[model] = (float(p.get("prompt") or 0), float(p.get("completion") or 0))
        if missing:
            near = {m: [i for i in listing if m.split("/")[-1].split("-")[0] in i][:8] for m in missing}
            raise SystemExit(f"unknown OpenRouter model(s): {missing}. Similar ids: {near}")
        return self.pricing

    def json_call(self, spec: str, prompt: str, stage: str, retries: int = 4) -> dict:
        model, _, effort = spec.partition("@")
        body = {"model": model, "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"}, "usage": {"include": True},
                # Cheapest provider first. Without this, pilot 3's DeepSeek calls were routed to a provider
                # charging ~10x the list price.
                "provider": {"sort": "price"}}
        if effort == "off":
            # For models that reason by default (e.g. DeepSeek): reasoning tokens are most of their cost.
            body["reasoning"] = {"enabled": False}
        elif effort:
            body["reasoning"] = {"effort": effort}
        data = json.dumps(body).encode()
        for attempt in range(retries):
            if self.max_usd is not None and self.total_cost > self.max_usd:
                raise BudgetExceeded(f"spent ${self.total_cost:.2f}, over the --max-usd cap of ${self.max_usd:.2f}")
            try:
                request = urllib.request.Request(f"{API}/chat/completions", data=data, headers={
                    "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
                with urllib.request.urlopen(request, timeout=self.timeout) as r:
                    reply = json.load(r)
                self._account(model, stage, reply.get("usage") or {})
                return parse_json(reply["choices"][0]["message"]["content"] or "")
            except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
                if attempt == retries - 1:
                    raise RuntimeError(f"{model}: {type(e).__name__}: {e}") from e
                time.sleep(2 ** attempt + 1)

    def _post(self, url: str, body: dict, model: str, retries: int = 4) -> dict:
        data = json.dumps(body).encode()
        for attempt in range(retries):
            if self.max_usd is not None and self.total_cost > self.max_usd:
                raise BudgetExceeded(f"spent ${self.total_cost:.2f}, over the --max-usd cap of ${self.max_usd:.2f}")
            try:
                request = urllib.request.Request(url, data=data, headers={
                    "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
                with urllib.request.urlopen(request, timeout=self.timeout) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                # 4xx other than rate limits won't succeed on retry; show the body, it says why.
                if e.code < 500 and e.code != 429 or attempt == retries - 1:
                    raise RuntimeError(f"{model}: HTTP {e.code}: {e.read()[:300]!r}") from e
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                if attempt == retries - 1:
                    raise RuntimeError(f"{model}: {type(e).__name__}: {e}") from e
            time.sleep(2 ** attempt + 1)

    def decide(self, model: str, state: str, questions: dict[str, str], stage: str) -> dict[str, float | None]:
        """P(true) for each yes/no question about `state`. A refused question comes back as None."""
        body = {"model": model, "state": state,
                "questions": {k: {"type": "noul", "instructions": v} for k, v in questions.items()}}
        reply = self._post(DECISIONS_API, body, model)
        usage = reply.get("usage") or {}
        self._account(model, stage, {"prompt_tokens": usage.get("input_tokens", 0),
                                     "completion_tokens": usage.get("output_tokens", 0), "cost": usage.get("cost")})
        answers = reply.get("answers") or {}
        return {k: (answers.get(k) or {}).get("noul") for k in questions}

    def rerank(self, model: str, query: str, documents: list[str], stage: str) -> list[float]:
        """Relevance score per document, in input order."""
        reply = self._post(f"{API}/rerank", {"model": model, "query": query, "documents": documents}, model)
        usage = reply.get("usage") or {}
        self._account(model, stage, {"prompt_tokens": usage.get("prompt_tokens") or usage.get("total_tokens", 0),
                                     "completion_tokens": 0, "cost": usage.get("cost")})
        scores = [0.0] * len(documents)
        for r in reply.get("results") or reply.get("data") or []:
            scores[r["index"]] = float(r.get("relevance_score", r.get("score", 0.0)))
        return scores

    def _account(self, model: str, stage: str, usage: dict):
        prompt_tokens, completion_tokens = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        cost = usage.get("cost")
        if cost is None:  # fall back to list prices if the provider didn't report cost
            p_in, p_out = self.pricing.get(model, (0.0, 0.0))
            cost = prompt_tokens * p_in + completion_tokens * p_out
        with self.lock:
            self.cost[stage] += float(cost)
            self.calls[stage] += 1
            self.tokens[stage][0] += prompt_tokens
            self.tokens[stage][1] += completion_tokens

    def report(self) -> str:
        lines = [f"{'stage':22s} {'calls':>7s} {'prompt tok':>12s} {'compl tok':>11s} {'USD':>9s}"]
        for stage in sorted(self.cost):
            p, c = self.tokens[stage]
            lines.append(f"{stage:22s} {self.calls[stage]:7d} {p:12,d} {c:11,d} {self.cost[stage]:9.3f}")
        lines.append(f"{'total':22s} {sum(self.calls.values()):7d} {'':12s} {'':11s} {self.total_cost:9.3f}")
        return "\n".join(lines)


def parse_json(text: str) -> dict:
    """Parse a JSON object, tolerating code fences or prose around it (some providers ignore json mode)."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise ValueError(f"no JSON object in reply: {text[:200]!r}")
        return json.loads(match.group(0))
