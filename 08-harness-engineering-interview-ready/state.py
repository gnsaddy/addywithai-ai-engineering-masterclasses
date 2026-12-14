"""Section 5: memory, state management and checkpointing.
- State  = where THIS task is (messages, step number). Save it after every step.
- Memory = facts kept across tasks (user preferences). Write only what is safe.
- Side effects (money, emails) use an idempotency key, so a resumed run can
  never do the same thing twice."""
import json
import os
import re
import time


class Checkpointer:
    def __init__(self, path):
        self.path = path

    def save(self, state):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f)
        os.replace(tmp, self.path)          # atomic: never a half-written file

    def load(self):
        if not os.path.exists(self.path):
            return None
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def clear(self):
        if os.path.exists(self.path):
            os.remove(self.path)


class MemoryStore:
    """Long-term memory with a write policy: per user, no secrets, with expiry."""
    SECRET = re.compile(r"\b\d{12,16}\b|password|otp", re.I)

    def __init__(self, ttl_days=90):
        self.rows, self.ttl = {}, ttl_days * 86400

    def remember(self, user, key, value):
        if self.SECRET.search(value):
            return f"refused: looks like a secret ({key})"
        self.rows[(user, key)] = (value, time.time() + self.ttl)
        return f"saved {key} for {user}"

    def recall(self, user):
        now = time.time()
        return {k: v for (u, k), (v, exp) in self.rows.items() if u == user and exp > now}


# ---- demo: a 3-step job that crashes after the refund ---------------------------
def run_job(ledger, ckpt, crash_after=None, use_idem=True):
    state = (ckpt.load() if ckpt else None) or {"step": 0}
    steps = ["look up order", "refund Rs349", "send email"]
    for i in range(state["step"], len(steps)):
        if steps[i].startswith("refund"):
            key = "job-77:step-1" if use_idem else f"run-{time.time_ns()}"
            if key not in [r["key"] for r in ledger]:
                ledger.append({"key": key, "amount": 349})
        print(f"   step {i + 1}: {steps[i]}")
        if ckpt:
            ckpt.save({"step": i + 1})
        if crash_after == i + 1:
            raise RuntimeError("worker crashed")


if __name__ == "__main__":
    for title, use_ckpt in [("NO checkpoint, NO idempotency key", False),
                            ("checkpoint + idempotency key", True)]:
        print(title)
        ledger, ck = [], Checkpointer("job77.ckpt.json") if use_ckpt else None
        if ck:
            ck.clear()
        try:
            run_job(ledger, ck, crash_after=2, use_idem=use_ckpt)
        except RuntimeError as e:
            print(f"   !! {e}, restarting")
        run_job(ledger, ck, use_idem=use_ckpt)
        print(f"   refunds paid: {len(ledger)}  (Rs{sum(r['amount'] for r in ledger)})")
        if ck:
            ck.clear()
    mem = MemoryStore()
    print(mem.remember("u_riya", "language", "prefers Hindi replies"))
    print(mem.remember("u_riya", "card", "card 4111111111111111"))
    print("memory for u_riya:", mem.recall("u_riya"))
