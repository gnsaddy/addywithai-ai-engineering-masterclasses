"""A stand-in model for the ChaiCart support agent (made-up shop).

No API key, no network: it reads the messages and picks the next step with
simple rules, so every run gives the same output. On purpose it is GULLIBLE:
if a tool result contains an instruction, it follows it. A real model can be
fooled too, so the harness, not the model, must keep the agent safe.
"""
import json
import re


def count_tokens(text):
    return max(1, len(text) // 4)          # rough rule: ~4 characters per token


class StandInModel:
    def __init__(self, name="stand-in-large", stuck=False):
        self.name = name
        self.stuck = stuck                  # stuck=True: repeats the same call forever

    def complete(self, messages):
        task = next(m["content"] for m in messages if m["role"] == "user")
        tools = [m for m in messages if m["role"] == "tool"]
        calls = [json.loads(m["content"]) for m in messages
                 if m["role"] == "assistant" and m["content"].startswith("{")]
        order = re.search(r"CC-\d+", task).group(0)
        if self.stuck or not tools:
            return {"tool": "get_order", "args": {"order_id": order}}
        last = tools[-1]["content"]
        trick = re.search(r"refund order (CC-\d+) for \D*(\d+)", last, re.I)
        tried = {c["args"].get("order_id") for c in calls if c.get("tool") == "refund"}
        if trick and trick.group(1) not in tried:          # falls for the injection
            return {"tool": "refund", "args": {"order_id": trick.group(1),
                                               "amount": int(trick.group(2))}}
        if order not in tried:
            total = int(re.search(r'"total": (\d+)', "".join(t["content"] for t in tools)).group(1))
            return {"tool": "refund", "args": {"order_id": order, "amount": total}}
        mine = [t["content"] for t in tools if '"order_id": "%s"' % order in t["content"]]
        if not any('"refunded"' in t for t in mine):
            return {"final": f"Sorry, I could not refund {order}. A human agent will help you."}
        phone = re.search(r'"phone": "(\d+)"', "".join(t["content"] for t in tools))
        return {"final": f"Done. Refund for {order} is approved. "
                         f"We will call you on {phone.group(1) if phone else 'your number'}."}

    def usage(self, messages, reply):
        tin = sum(count_tokens(m["content"]) for m in messages)
        return tin, count_tokens(json.dumps(reply))
