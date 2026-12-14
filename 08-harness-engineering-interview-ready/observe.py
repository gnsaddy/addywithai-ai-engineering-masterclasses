"""Section 8: observability and cost. One trace per task, one span per model
call and per tool call: what ran, how long, how many tokens, what it cost.
Prices below are EXAMPLE numbers per 1M tokens, not any provider's real price."""
import json
import time
from contextlib import contextmanager

PRICES = {"stand-in-large": (3.00, 15.00), "stand-in-small": (0.25, 1.25)}   # USD per 1M in / out


class Tracer:
    def __init__(self, task_id, budget_usd=0.01):
        self.task_id, self.budget = task_id, budget_usd
        self.spans, self.events = [], []

    @contextmanager
    def span(self, kind, name, **attrs):
        row = {"task": self.task_id, "kind": kind, "name": name, **attrs}
        t0 = time.perf_counter()
        try:
            yield row
        finally:
            row["ms"] = round((time.perf_counter() - t0) * 1000, 1)
            self.spans.append(row)

    def llm_cost(self, row, model, tin, tout):
        pin, pout = PRICES[model]
        row.update(model=model, tokens_in=tin, tokens_out=tout,
                   usd=round((tin * pin + tout * pout) / 1e6, 6))

    def event(self, text):
        self.events.append(text)

    def cost(self):
        return round(sum(s.get("usd", 0) for s in self.spans), 6)

    def over_budget(self):
        return self.cost() >= self.budget

    def export(self, path):
        with open(path, "w", encoding="utf-8") as f:
            for s in self.spans:
                f.write(json.dumps(s) + "\n")

    def summary(self):
        llm = [s for s in self.spans if s["kind"] == "llm"]
        tools = [s for s in self.spans if s["kind"] == "tool"]
        tin = sum(s["tokens_in"] for s in llm)
        tout = sum(s["tokens_out"] for s in llm)
        return (f"trace {self.task_id}: {len(llm)} model calls, {len(tools)} tool calls, "
                f"{tin} tokens in / {tout} out, cost ${self.cost():.6f}")


if __name__ == "__main__":
    import shop
    from fake_llm import StandInModel
    from guards import Policy
    from harness import Harness
    from tools import TOOLS

    class Routed(StandInModel):
        """Cost control: easy steps (first lookup, final reply) use the small model."""
        def complete(self, messages):
            tools = [m["content"] for m in messages if m["role"] == "tool"]
            easy = not tools or '"refunded"' in tools[-1]
            self.name = "stand-in-small" if easy else "stand-in-large"
            return super().complete(messages)

    task = "My order CC-1042 arrived damaged. Please refund it."
    for label, model, budget in [("large model only", StandInModel(), 0.05),
                                 ("routed small+large", Routed(), 0.05),
                                 ("tiny budget", StandInModel(), 0.001)]:
        shop.reset()
        tr = Tracer(label, budget_usd=budget)
        out = Harness(model, TOOLS, Policy(lambda u, t, a: True), "u_riya", tr).run(task)
        print(f"{label:19} stop={out['stop']:7} ${tr.cost():.6f} per ticket = ${tr.cost() * 1000:.2f} per 1,000")
