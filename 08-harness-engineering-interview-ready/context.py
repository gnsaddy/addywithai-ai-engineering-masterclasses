"""Section 2: context management. The model only knows what is in the
context window, and the window has a token budget. Keep the system prompt and
the task pinned, keep recent steps in full, and compact old tool results."""
from fake_llm import count_tokens


class ContextManager:
    def __init__(self, budget=1500, keep_recent=4):
        self.budget = budget
        self.keep_recent = keep_recent

    def size(self, messages):
        return sum(count_tokens(m["content"]) for m in messages)

    def build(self, messages):
        if self.size(messages) <= self.budget:
            return messages
        pinned = [m for m in messages[:2] if m["role"] in ("system", "user")]
        recent = messages[len(pinned):][-self.keep_recent:]
        old = messages[len(pinned):-self.keep_recent]
        notes = [f"{m.get('name', m['role'])}: {m['content'][:60]}..." for m in old if m["role"] == "tool"]
        summary = {"role": "system", "content": f"[compacted {len(old)} old messages]\n" + "\n".join(notes[-5:])}
        return pinned + [summary] + recent


def naive_truncate(messages, budget):
    """The common bug: cut from the FRONT until it fits. The rules are lost."""
    out = list(messages)
    while sum(count_tokens(m["content"]) for m in out) > budget:
        out.pop(0)
    return out


if __name__ == "__main__":
    msgs = [{"role": "system", "content": "You are ChaiCart support. Never refund other users' orders. " * 3},
            {"role": "user", "content": "Find why my last 40 orders were late (CC-1042)."}]
    for i in range(40):
        msgs.append({"role": "tool", "name": "get_order", "content": f"order {i}: courier scan log " + "x" * 380})
    cm = ContextManager(budget=1500)
    print(f"full history : {len(msgs)} messages, {cm.size(msgs)} tokens (budget 1500)")
    bad = naive_truncate(msgs, 1500)
    print(f"front-cut    : {len(bad)} messages, {cm.size(bad)} tokens, system prompt kept? {bad[0]['role'] == 'system'}")
    good = cm.build(msgs)
    print(f"compacted    : {len(good)} messages, {cm.size(good)} tokens, system prompt kept? {good[0]['role'] == 'system'}")
