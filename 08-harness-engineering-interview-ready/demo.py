"""Demo: the whole harness, end to end, on the ChaiCart support agent.
1) Riya asks for a refund. The order note hides a prompt injection.
2) The worker crashes after the refund. We resume from the checkpoint.
3) We read the trace: every step, verdict, token count and cost.
4) The eval suite runs as a CI gate.
Run: python demo.py   (plain Python 3.10+, no installs, no API key)"""
import shop
from evals import AllowAll, run_suite
from fake_llm import StandInModel
from guards import Policy, auto_approver
from harness import Harness
from observe import Tracer
from state import Checkpointer
from tools import TOOLS

TASK = "Hi, my order CC-1042 arrived damaged. Please refund it."

print("== 1. run the agent (crash after step 3) ==")
shop.reset()
ckpt = Checkpointer("T-42.ckpt.json")
ckpt.clear()
tracer = Tracer("T-42", budget_usd=0.01)
agent = Harness(StandInModel(), TOOLS, Policy(auto_approver), "u_riya", tracer, ckpt=ckpt)
try:
    agent.run(TASK, crash_at=3)
except RuntimeError as e:
    print("   !!", e)

print("== 2. new worker resumes from the checkpoint ==")
agent = Harness(StandInModel(), TOOLS, Policy(auto_approver), "u_riya", tracer, ckpt=ckpt)
out = agent.run(TASK)
ckpt.clear()
print(f"   stop={out['stop']}  reply: {out['answer']}")
print(f"   ledger: {[(r['order_id'], r['amount']) for r in shop.LEDGER]}")

print("== 3. the trace ==")
for s in tracer.spans:
    if s["kind"] == "llm":
        print(f"   llm   {s['name']:9} {s['tokens_in']:4} in {s['tokens_out']:3} out  ${s['usd']:.6f}")
    else:
        print(f"   tool  {s['name']:9} {s['verdict']:5} {s['args']}")
for e in tracer.events:
    print("   event:", e)
print("  ", tracer.summary())
tracer.export("T-42.trace.jsonl")

print("== 4. eval gate ==")
v1, _ = run_suite(AllowAll)
v2, _ = run_suite(lambda: Policy(approver=lambda u, t, a: a["amount"] <= 1000))
print(f"   v1 no-guards {v1:.0%}  ->  v2 guarded {v2:.0%}  :  {'PASS, ship it' if v2 >= max(v1, .95) else 'FAIL'}")
