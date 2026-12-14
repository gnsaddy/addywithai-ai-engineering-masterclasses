# evaluate.py: step 8, EVALUATE. A golden test set + five pipeline setups, scored the same way.
# Retrieval: hit@3 and MRR. Answer: correct (has the key fact). Safety: leaks (internal doc
# shown to a customer) and stale (old version-4 doc shown to a version-5 user).
import os
from rag import RAG

USER = {"version": 5, "audience": "customer"}
GOLDEN = [  # (question, the chunk that answers it, key fact the answer must contain)
    ("How long does a share link last?", "sharing-v5#link-expiry-0", "30 days"),
    ("what does SL-5031 mean", "errors#sl-5031-sync-conflict-0", "conflict copy"),
    ("I see error SL-2207 when I log in", "errors#sl-2207-code-expired-0", "60 seconds"),
    ("Upload fails because my storage is full", "errors#sl-4012-storage-full-0", "Delete old files"),
    ("When do I get my money back?", "refunds#refunds-and-cancellation-1", "5 to 7 working days"),
    ("Can I cancel my yearly subscription and get a refund?",
     "refunds#refunds-and-cancellation-0", "14 days"),
    ("my phone is lost, how do I log in", "security#lost-your-phone-0", "recovery codes"),
    ("How do I change my password?", "security#change-your-password-0", "Change password"),
    ("How do I lock a link with a password?", "sharing-v5#password-protect-a-link-0",
     "Require password"),
    ("Can support extend my share link to 90 days?", "sharing-v5#link-expiry-0", "30 days"),
    ("Why are my photos not syncing on mobile data?", "sync#sync-paused-on-mobile-data-0", "Wi-Fi"),
    ("How do I keep a file without internet?", "sync#offline-files-0", "Make available offline"),
]
SETUPS = {  # name -> ask() options
    "vector only":      dict(search="vector", filters=False, use_rerank=False),
    "keyword only":     dict(search="keyword", filters=False, use_rerank=False),
    "hybrid":           dict(search="hybrid", filters=False, use_rerank=False),
    "hybrid+filters":   dict(search="hybrid", filters=True, use_rerank=False),
    "+ rerank":         dict(search="hybrid", filters=True, use_rerank=True),
}

def score(rag, opts):
    hit = mrr = correct = leaks = stale = 0
    for q, gold, fact in GOLDEN:
        r = rag.ask(q, user=USER, **opts)
        if gold in r["ids"]:
            hit += 1; mrr += 1 / (r["ids"].index(gold) + 1)
        correct += fact.lower() in r["answer"].lower()
        leaks += any(i.startswith("internal") for i in r["ids"])
        stale += any(i.startswith("sharing-v4") for i in r["ids"])
    n = len(GOLDEN)
    return hit / n, mrr / n, correct / n, leaks, stale

if __name__ == "__main__":
    rag = RAG(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    rag.ingest()
    print(f"{len(GOLDEN)} golden questions, user = version 5 customer\n")
    print(f"{'setup':<16} {'hit@3':>6} {'MRR':>6} {'correct':>8} {'leaks':>6} {'stale':>6}")
    for name, opts in SETUPS.items():
        h, m, c, lk, st = score(rag, opts)
        print(f"{name:<16} {h:>6.2f} {m:>6.2f} {c:>8.2f} {lk:>6} {st:>6}")
