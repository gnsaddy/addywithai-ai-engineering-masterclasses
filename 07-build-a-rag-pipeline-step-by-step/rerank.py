# rerank.py: RERANKING. Stage 1 (hybrid search) casts a wide net; stage 2 reads the
# question and each candidate TOGETHER and re-orders them. This scorer is a stand-in for a
# cross-encoder (for example a BGE or ms-marco reranker, or a rerank API).
import re
from embed import features, words

def rerank_score(query, text):
    q = {f for f, _ in features(query)}
    t = {f for f, _ in features(text)}
    coverage = len(q & t) / max(len(q), 1)            # how much of the question it answers
    codes = [w for w in words(query) if re.search(r"\d", w)]
    exact = sum(w in text.lower() for w in codes)      # exact codes and numbers matter
    head = text.split(":")[0].lower()                  # does the heading match the ask?
    on_topic = sum(w in head for w in words(query)) * 0.2
    asks_time = re.match(r"(when|how long|how many days)", query.lower())
    has_time = re.search(r"\d+ (to \d+ )?(working )?(days|seconds)", text)
    answer_type = 0.5 if asks_time and has_time else 0       # a "when" question wants a time
    return coverage + exact + on_topic + answer_type

def rerank(db, query, ids, top=3):
    marks = ",".join("?" * len(ids))
    texts = dict(db.execute(f"SELECT id, text FROM chunks WHERE id IN ({marks})", ids))
    return sorted(ids, key=lambda i: -rerank_score(query, texts[i]))[:top]

if __name__ == "__main__":
    import os
    from store import build
    from retrieve import hybrid_search
    db = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    q = "when do I get my money back"
    wide = hybrid_search(db, q, k=10)
    print("stage 1:", wide[:3])
    print("stage 2:", rerank(db, q, wide))
