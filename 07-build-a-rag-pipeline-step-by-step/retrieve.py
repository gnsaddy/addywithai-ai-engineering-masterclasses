# retrieve.py: step 5, RETRIEVE. Vector search, keyword (BM25) search, hybrid search with
# Reciprocal Rank Fusion, and metadata filters applied INSIDE both searches.
import json, re
from embed import embed, cosine, STOP

FILTER_COLUMNS = {"version", "audience", "doc_type"}   # only these columns can be filtered

def where(filters):                  # {"version": 5, "audience": "customer"} -> safe SQL
    sql, args = [], []
    for col, val in (filters or {}).items():
        if col not in FILTER_COLUMNS: raise ValueError(f"unknown filter {col}")
        if col == "version":         # docs with no version apply to every version
            sql.append("(c.version = ? OR c.version IS NULL)")
        else:
            sql.append(f"c.{col} = ?")
        args.append(val)
    return (" AND " + " AND ".join(sql)) if sql else "", args

def vector_search(db, query, k=5, filters=None):
    w, args = where(filters)
    q = embed(query)
    rows = db.execute(f"SELECT c.id, c.vec FROM chunks c WHERE 1=1{w}", args).fetchall()
    scored = sorted(((cosine(q, json.loads(v)), cid) for cid, v in rows), key=lambda x: -x[0])
    return [cid for s, cid in scored[:k] if s > 0]

def keyword_search(db, query, k=5, filters=None):
    terms = [t for t in re.findall(r"\w+", query.lower()) if t not in STOP]
    if not terms: return []
    match = " OR ".join(f'"{t}"' for t in terms)          # quoted: user text can't break the query
    w, args = where(filters)
    rows = db.execute(f"""SELECT c.id FROM chunks_fts f JOIN chunks c ON c.id = f.id
                          WHERE chunks_fts MATCH ?{w} ORDER BY bm25(chunks_fts) LIMIT ?""",
                      [match, *args, k]).fetchall()
    return [r[0] for r in rows]

def rrf(*ranked_lists, k=60):        # Reciprocal Rank Fusion: score = sum of 1 / (k + rank)
    score = {}
    for ranked in ranked_lists:
        for rank, cid in enumerate(ranked, start=1):
            score[cid] = score.get(cid, 0) + 1 / (k + rank)
    return sorted(score, key=score.get, reverse=True)

def hybrid_search(db, query, k=5, filters=None, pool=10):
    return rrf(keyword_search(db, query, pool, filters), vector_search(db, query, pool, filters))[:k]

if __name__ == "__main__":
    import os
    from store import build
    db = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    for q in ["error SL-4012", "when do I get my money back"]:
        print(f'Q: "{q}"')
        print("  keyword ", keyword_search(db, q, 3))
        print("  vector  ", vector_search(db, q, 3))
        print("  hybrid  ", hybrid_search(db, q, 3))
