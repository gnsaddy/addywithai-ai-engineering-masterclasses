# chunk.py: step 2, CHUNK. Split on headings, keep the title path, cap the size, add overlap.
import hashlib, re
from dataclasses import dataclass
from load import load_folder

MAX_TOKENS, OVERLAP = 60, 1          # small on purpose for the demo; real docs: 200-500 tokens

@dataclass
class Chunk:
    chunk_id: str                    # doc#heading-n, stable across runs
    doc_id: str
    heading: str                     # title path, e.g. "Share links > Link expiry"
    text: str
    meta: dict
    hash: str = ""

def tokens(text):                    # rough count: 1 word = about 1.3 tokens
    return int(len(text.split()) * 1.3)

def sections(doc):                   # [(heading path, body)] from '#' and '##' lines
    title, out = doc.meta["title"], []
    for block in re.split(r"\n(?=## )", doc.text):
        lines = block.strip().splitlines()
        if lines[0].startswith("# "): title, lines = lines[0][2:], lines[1:]
        if lines and lines[0].startswith("## "):
            out.append((f"{title} > {lines[0][3:]}", " ".join(lines[1:])))
    return out

def split_long(body):                # sentence windows under MAX_TOKENS, 1 sentence overlap
    sents, parts, cur = re.split(r"(?<=[.!?])\s+", body), [], []
    for s in sents:
        if cur and tokens(" ".join(cur + [s])) > MAX_TOKENS:
            parts.append(" ".join(cur)); cur = cur[-OVERLAP:]
        cur.append(s)
    return parts + [" ".join(cur)]

def chunk_doc(doc):
    out = []
    for heading, body in sections(doc):
        slug = re.sub(r"[^a-z0-9]+", "-", heading.split(" > ")[-1].lower()).strip("-")
        for i, part in enumerate(split_long(body)):
            text = f"{heading}: {part}"          # the heading travels with the text
            h = hashlib.sha256(text.encode()).hexdigest()[:12]
            out.append(Chunk(f"{doc.doc_id}#{slug}-{i}", doc.doc_id, heading, text, doc.meta, h))
    return out

if __name__ == "__main__":
    import os
    docs = load_folder(os.path.join(os.path.dirname(__file__), "data"))
    chunks = [c for d in docs for c in chunk_doc(d)]
    print(len(chunks), "chunks")
    for c in chunks[:4]: print(f"  {c.chunk_id:<28} {tokens(c.text):>3} tok  {c.text[:58]}...")
    long = [c for c in chunks if c.doc_id == "refunds"]
    print("refunds.txt ->", [f"{c.chunk_id} ({tokens(c.text)} tok)" for c in long])
