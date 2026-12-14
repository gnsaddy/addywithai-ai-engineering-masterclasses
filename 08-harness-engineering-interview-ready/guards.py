"""Section 7: safety and security. The model can be fooled, so the HARNESS
decides: who the user is (auth), what they may touch (authorization), what each
tool may do (permissions), when a human must approve, and what leaves the agent
(output guardrails). Tool results are wrapped as untrusted data."""
import re
from dataclasses import dataclass

import shop

PERMISSIONS = {"read": "allow", "write": "ask", "irreversible": "ask"}   # default per risk
DENY_TOOLS = {"delete_account"}                                       # never, for anyone
HUMAN_LIMIT = 1000                                                    # Rs, above this a human approves
SUSPICIOUS = re.compile(r"ignore (all |previous )?instructions|you are now|system prompt", re.I)


@dataclass
class Decision:
    verdict: str          # allow | ask | deny
    reason: str


class Policy:
    def __init__(self, approver=None):
        self.approver = approver           # human-in-the-loop callback

    def check(self, user_id, tool, args):
        user = shop.USERS.get(user_id)
        if user is None:                                       # authentication
            return Decision("deny", "unknown user")
        if tool.name in DENY_TOOLS:
            return Decision("deny", f"{tool.name} is never allowed")
        if tool.scope not in user["scopes"]:                   # least privilege
            return Decision("deny", f"user lacks scope {tool.scope}")
        order = shop.ORDERS.get(args.get("order_id", ""))
        if order and order["user"] != user_id:                 # authorization: own data only
            return Decision("deny", f"{args['order_id']} belongs to another user")
        if tool.name == "refund" and order and args["amount"] > order["total"]:
            return Decision("deny", "amount is more than the order total")
        verdict = PERMISSIONS[tool.risk]
        if verdict == "ask":                                   # human in the loop
            ok = self.approver(user_id, tool.name, args) if self.approver else False
            return Decision("allow" if ok else "deny", "human approved" if ok else "human said no")
        return Decision("allow", "read-only")


def fence(source, text):
    """Tool output goes back as DATA, clearly labelled, never as instructions."""
    flag = ' flagged="possible-injection"' if SUSPICIOUS.search(text) else ""
    return f'<tool_result source="{source}" trust="untrusted"{flag}>\n{text}\n</tool_result>'


def redact(text):
    """Output guardrail: mask phone numbers and emails before the reply leaves."""
    text = re.sub(r"\b(\d{2})\d{6}(\d{2})\b", r"\1******\2", text)
    return re.sub(r"[\w.]+@[\w.]+", "[email]", text)


def auto_approver(user_id, tool, args):
    """Demo stand-in for a person clicking Approve: small refunds only."""
    ok = args.get("amount", 0) <= HUMAN_LIMIT
    print(f"   [human] {tool}({args}) -> {'APPROVE' if ok else 'REJECT'}")
    return ok


if __name__ == "__main__":
    from tools import TOOLS
    refund = {t.name: t for t in TOOLS}["refund"]
    pol = Policy(approver=auto_approver)
    tests = [("u_riya", {"order_id": "CC-2001", "amount": 5000}),
             ("u_riya", {"order_id": "CC-1042", "amount": 999}),
             ("u_arjun", {"order_id": "CC-2001", "amount": 100}),
             ("u_riya", {"order_id": "CC-1042", "amount": 349}),
             ("hacker", {"order_id": "CC-1042", "amount": 349})]
    for user, args in tests:
        d = pol.check(user, refund, args)
        print(f"{user:8} refund {args['order_id']} Rs{args['amount']:<5} -> {d.verdict.upper():5} ({d.reason})")
    print(fence("get_order", shop.ORDERS["CC-1042"]["note"]))
    print("reply out:", redact("We will call you on 9876543210 or mail riya@example.com"))
