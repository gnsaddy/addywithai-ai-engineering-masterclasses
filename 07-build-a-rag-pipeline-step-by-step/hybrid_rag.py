# hybrid_rag.py: HYBRID RAG. Some answers live in text (help pages), some live in a table
# (plans, prices, limits). Route the question: numbers and plans -> SQL on the table,
# how-to -> text search. Then give the model BOTH kinds of context.
import csv, os, re, sqlite3

def plans_db(path):                  # the same plans.csv, as a real SQL table
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE plans (plan TEXT, storage_gb INT, price INT, max_file_gb INT,"
               " devices TEXT)")
    rows = [(r["plan"], int(r["storage_gb"]), int(r["price_inr_month"]), int(r["max_file_gb"]),
             r["devices"]) for r in csv.DictReader(open(path, encoding="utf-8"))]
    db.executemany("INSERT INTO plans VALUES (?,?,?,?,?)", rows)
    return db

def route(question):                 # in production an LLM or a small classifier does this
    q = question.lower()
    needs_table = bool(re.search(r"\d+\s*gb|plan|price|cost|cheapest|rs\b", q))
    needs_text = not needs_table or bool(re.search(r"how|can i|password|share", q))
    return {"table": needs_table, "text": needs_text}

def sql_facts(pdb, question):        # question -> a safe, fixed SQL query (no SQL written by users)
    q = question.lower()
    size = re.search(r"(\d+)\s*gb\s*(file|video)", q)
    space = re.search(r"(\d+)\s*gb", q)
    if size:
        rows = pdb.execute("SELECT * FROM plans WHERE max_file_gb >= ? ORDER BY price LIMIT 1",
                           (int(size.group(1)),))
        why = f"cheapest plan for a {size.group(1)} GB file"
    elif space:
        rows = pdb.execute("SELECT * FROM plans WHERE storage_gb >= ? ORDER BY price LIMIT 1",
                           (int(space.group(1)),))
        why = f"cheapest plan with {space.group(1)} GB storage"
    else:
        rows, why = pdb.execute("SELECT * FROM plans ORDER BY price"), "all plans"
    return [{"source": "plans table, SQL", "updated": "live",
             "text": f"Plans > {p} plan ({why}): {p} plan costs Rs {price} per month, "
                     f"gives {gb} GB storage, files up to {f} GB, {d} devices."}
            for p, gb, price, f, d in rows]

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    pdb = plans_db(os.path.join(here, "data", "plans.csv"))
    for q in ["Which plan do I need for a 30 GB video file, and how do I lock the link with a password?",
              "How do I turn on two-step verification?"]:
        print(f'Q: "{q}"\n  route: {route(q)}')
        if route(q)["table"]: print("  SQL  :", sql_facts(pdb, q)[0]["text"])
