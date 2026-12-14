"""Section 3: tools and skills. A tool = name + clear description + typed
parameters + risk level + the scope it needs. The registry checks every call
before it runs and returns errors the model can act on."""
import json
from dataclasses import dataclass, field

import shop


class ToolError(Exception):
    pass


@dataclass
class Tool:
    name: str
    description: str
    params: dict                  # {"order_id": str, "amount": int}
    risk: str                     # "read" | "write" | "irreversible"
    scope: str                    # permission the user must have
    fn: callable = field(repr=False)


class ToolRegistry:
    def __init__(self, tools, max_chars=600):
        self.tools = {t.name: t for t in tools}
        self.max_chars = max_chars

    def schemas(self):            # what the model sees: short and typed
        return [{"name": t.name, "description": t.description,
                 "params": {k: v.__name__ for k, v in t.params.items()}}
                for t in self.tools.values()]

    def call(self, name, args, **ctx):
        if name not in self.tools:
            raise ToolError(f"unknown tool '{name}'. Use one of: {sorted(self.tools)}")
        tool = self.tools[name]
        for key, typ in tool.params.items():
            if key not in args:
                raise ToolError(f"missing '{key}' ({typ.__name__}) for {name}")
            if not isinstance(args[key], typ):
                raise ToolError(f"'{key}' must be {typ.__name__}, got {args[key]!r}")
        extra = set(args) - set(tool.params)
        if extra:
            raise ToolError(f"unexpected {sorted(extra)} for {name}")
        out = json.dumps(tool.fn(**args, **ctx))
        return out[:self.max_chars] + (" ...[cut]" if len(out) > self.max_chars else "")


# ---- the ChaiCart tools --------------------------------------------------------
def get_order(order_id, **ctx):
    if order_id not in shop.ORDERS:
        raise ToolError(f"no order {order_id}. Ask the customer to check the id.")
    return {"order_id": order_id, **shop.ORDERS[order_id]}


def refund(order_id, amount, idem_key="", **ctx):
    done = [r for r in shop.LEDGER if r["idem_key"] == idem_key]
    if done:                                   # same step re-run: no second payment
        return {**done[0], "replayed": True}
    row = {"order_id": order_id, "amount": amount, "idem_key": idem_key}
    shop.LEDGER.append(row)
    return {**row, "status": "refunded"}


TOOLS = [
    Tool("get_order", "Look up one order by id (CC-1234). Read only.",
         {"order_id": str}, "read", "orders:read", get_order),
    Tool("refund", "Refund an order. Money moves: needs approval.",
         {"order_id": str, "amount": int}, "irreversible", "refunds:request", refund),
]


# ---- skills: instructions loaded only when needed (progressive disclosure) ----
SKILLS = {
    "refund-policy": ("Rules for refunds and damaged items",
                      "Refund only the customer's own order. Max = order total. "
                      "Damaged item with photo: full refund. Over Rs1000: human approves. " * 6),
    "shipping-delays": ("What to say when a parcel is late",
                        "Check courier status first. Under 3 days late: apologise + new ETA. " * 6),
    "gst-invoices": ("How to resend a GST invoice",
                     "Verify email on file. Never send invoices to a new address. " * 6),
}


def skill_index():                 # only name + one line goes into every prompt
    return "\n".join(f"- {k}: {d}" for k, (d, _) in SKILLS.items())


def load_skill(name):              # full text only when the model asks for it
    return SKILLS[name][1]


if __name__ == "__main__":
    from fake_llm import count_tokens
    reg = ToolRegistry(TOOLS)
    print("schema the model sees:", json.dumps(reg.schemas()[1]))
    for name, args in [("get_order", {"order_id": 1042}),
                       ("refund", {"order_id": "CC-1042"}),
                       ("cancel_order", {"order_id": "CC-1042"})]:
        try:
            reg.call(name, args)
        except ToolError as e:
            print(f"{name}: ToolError -> {e}")
    all_inline = sum(count_tokens(d + t) for d, t in SKILLS.values())
    print(f"skills: all inline = {all_inline} tokens, index only = {count_tokens(skill_index())} tokens")
