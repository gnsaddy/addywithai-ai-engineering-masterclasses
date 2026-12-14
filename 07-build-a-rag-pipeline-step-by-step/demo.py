# demo.py: the full pipeline end to end on a copy of the docs.
# 1) ingest  2) ask three real questions  3) a doc changes, re-ingest only that  4) evaluate
import os, shutil, tempfile, time
from rag import RAG
from evaluate import USER, score, SETUPS

here = os.path.dirname(os.path.abspath(__file__))
work = os.path.join(tempfile.mkdtemp(), "data")
shutil.copytree(os.path.join(here, "data"), work)
rag = RAG(work)

print("== 1. Ingest: load -> chunk -> embed -> store")
t = time.perf_counter(); stats = rag.ingest()
print(f"{len(os.listdir(work))} files -> {stats} in {(time.perf_counter() - t) * 1000:.1f} ms")

print("\n== 2. Ask as a version 5 customer")
for q in ["what does SL-5031 mean",
          "Which plan do I need for a 30 GB video file, and how do I lock the link with a password?"]:
    r = rag.ask(q, user=USER)
    print(f"Q: {q}\n  top 3 : {r['ids']}\n  A: {r['answer']}")
q = "Can support extend my share link to 90 days?"
print(f"Q: {q}")
print("  no filters  : A:", rag.ask(q, user=USER, filters=False)["answer"])
print("  with filters: A:", rag.ask(q, user=USER)["answer"])

print("\n== 3. The docs change: share links now last 45 days")
path = os.path.join(work, "sharing-v5.md")
text = open(path).read().replace("last 30 days", "last 45 days")
open(path, "w").write(text)
print("re-ingest ->", rag.ingest())
print("A:", rag.ask("How long does a share link last?", user=USER)["answer"])

print("\n== 4. Evaluate the final setup on the golden set")
h, m, c, lk, st = score(rag, SETUPS["+ rerank"])
print(f"hit@3 {h:.2f}  MRR {m:.2f}  correct {c:.2f}  leaks {lk}  stale {st}")
print("correct dropped: the golden set still says 30 days. Update it when the docs change.")
