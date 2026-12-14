# rag.py: the whole pipeline in one class.
# Offline : load -> chunk -> embed -> store        (ingest)
# Online  : retrieve -> rerank -> augment -> generate  (ask)
import os, time
from load import load_folder
from chunk import chunk_doc
from store import connect, upsert
from retrieve import vector_search, keyword_search, hybrid_search
from rerank import rerank
from augment import build_prompt
from generate import generate
from hybrid_rag import plans_db, route, sql_facts

class RAG:
    def __init__(self, folder, db_path=":memory:"):
        self.folder, self.db = folder, connect(db_path)
        self.pdb = plans_db(os.path.join(folder, "plans.csv"))

    def ingest(self):
        chunks = [c for d in load_folder(self.folder) for c in chunk_doc(d)]
        return upsert(self.db, chunks)

    def ask(self, question, user=None, search="hybrid", filters=True, use_rerank=True,
            structured=True):
        t, ms = time.perf_counter(), {}
        flt = user if filters else None                   # the user's version + audience
        find = {"vector": vector_search, "keyword": keyword_search, "hybrid": hybrid_search}[search]
        ids = find(self.db, question, 10, flt)
        ms["retrieve"] = time.perf_counter() - t
        ids = rerank(self.db, question, ids, 3) if use_rerank and ids else ids[:3]
        ms["rerank"] = time.perf_counter() - t - ms["retrieve"]
        marks = ",".join("?" * len(ids))
        rows = {r[0]: r for r in self.db.execute(
            f"SELECT id, text, source, updated FROM chunks WHERE id IN ({marks})", ids)}
        ctx = [{"id": i, "text": rows[i][1], "source": rows[i][2], "updated": rows[i][3]}
               for i in ids]
        if structured and route(question)["table"]:       # hybrid RAG: table facts go first
            ctx = sql_facts(self.pdb, question) + ctx
        prompt, used = build_prompt(question, ctx)
        answer = generate(prompt)
        ms["total"] = time.perf_counter() - t
        return {"answer": answer, "ids": ids, "sources": [c["source"] for c in ctx],
                "tokens": used, "ms": {k: round(v * 1000, 2) for k, v in ms.items()}}

if __name__ == "__main__":
    import sys
    rag = RAG(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    print("ingest:", rag.ingest())
    q = " ".join(sys.argv[1:]) or "How long does a share link last?"
    r = rag.ask(q, user={"version": 5, "audience": "customer"})
    print("Q:", q); print("A:", r["answer"]); print("sources:", r["sources"], "| ms:", r["ms"])
