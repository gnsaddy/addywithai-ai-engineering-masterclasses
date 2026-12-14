# store.py: step 4, STORE. One SQLite file holds three things side by side:
#   chunks      -> text + metadata columns (for filters) + the vector (as JSON)
#   chunks_fts  -> an FTS5 keyword index (BM25 ranking is built in)
# Incremental: a chunk is re-embedded only when its hash changes.
import json, sqlite3
from embed import embed

SCHEMA = """
CREATE TABLE IF NOT EXISTS chunks (
  id TEXT PRIMARY KEY, doc_id TEXT, heading TEXT, text TEXT, hash TEXT,
  doc_type TEXT, version INTEGER, audience TEXT, updated TEXT, source TEXT, vec TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(id UNINDEXED, heading, text);
"""

def connect(path="skylocker.db"):
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    return db

def upsert(db, chunks):
    stats = {"added": 0, "updated": 0, "unchanged": 0, "removed": 0}
    old = dict(db.execute("SELECT id, hash FROM chunks"))
    for c in chunks:
        if old.get(c.chunk_id) == c.hash:
            stats["unchanged"] += 1; continue           # same text: skip the embedding call
        stats["updated" if c.chunk_id in old else "added"] += 1
        m = c.meta
        db.execute("INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                   (c.chunk_id, c.doc_id, c.heading, c.text, c.hash, m["doc_type"], m["version"],
                    m["audience"], m.get("updated"), m["source"], json.dumps(embed(c.text))))
        db.execute("DELETE FROM chunks_fts WHERE id = ?", (c.chunk_id,))
        db.execute("INSERT INTO chunks_fts VALUES (?,?,?)", (c.chunk_id, c.heading, c.text))
    gone = set(old) - {c.chunk_id for c in chunks}      # deleted pages leave the index too
    for cid in gone:
        db.execute("DELETE FROM chunks WHERE id = ?", (cid,))
        db.execute("DELETE FROM chunks_fts WHERE id = ?", (cid,))
    stats["removed"] = len(gone)
    db.commit()
    return stats

def build(folder, path=":memory:"):  # load + chunk + store a whole folder in one call
    from load import load_folder
    from chunk import chunk_doc
    db = connect(path)
    upsert(db, [c for d in load_folder(folder) for c in chunk_doc(d)])
    return db

if __name__ == "__main__":
    import os, time
    from load import load_folder
    from chunk import chunk_doc
    here = os.path.dirname(os.path.abspath(__file__))
    db = connect(os.path.join(here, "skylocker.db"))
    chunks = [c for d in load_folder(os.path.join(here, "data")) for c in chunk_doc(d)]
    for run in (1, 2):               # run 2: nothing changed, so nothing is re-embedded
        t = time.perf_counter(); stats = upsert(db, chunks)
        print(f"run {run}:", stats, f"{(time.perf_counter() - t) * 1000:.1f} ms")
    for row in db.execute("SELECT id, version, audience FROM chunks WHERE doc_id LIKE 'sharing%'"):
        print("  ", row)
