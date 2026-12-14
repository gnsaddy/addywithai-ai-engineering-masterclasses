# augment.py: step 6, AUGMENT. Put the retrieved chunks into the prompt, numbered, with
# sources, inside a token budget, plus clear rules for the model.
from chunk import tokens

RULES = ("You are SkyLocker's help bot. Answer ONLY from the context below. "
         "Cite sources like [1]. If the context does not contain the answer, say: "
         "I don't know based on the SkyLocker help docs.")

def build_prompt(question, chunks, budget=300):
    parts, used = [], 0
    for i, c in enumerate(chunks, start=1):           # best chunk first: it survives the budget
        cost = tokens(c["text"])
        if used + cost > budget: break
        parts.append(f"[{i}] ({c['source']}, updated {c['updated']}) {c['text']}")
        used += cost
    context = "\n".join(parts) or "(no context found)"
    return f"{RULES}\n\nContext:\n{context}\n\nQuestion: {question}\nAnswer:", used

if __name__ == "__main__":
    demo = [{"source": "sharing-v5.md", "updated": "2026-09-01",
             "text": "Share links > Link expiry: Share links last 30 days by default."}]
    prompt, used = build_prompt("How long does a share link last?", demo)
    print(prompt); print(f"({used} context tokens)")
