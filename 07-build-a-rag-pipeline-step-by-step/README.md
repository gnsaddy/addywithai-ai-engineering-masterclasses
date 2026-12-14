# Learn to Build a RAG Pipeline Step by Step: masterclass code

A complete RAG pipeline you can read in one sitting: **load → chunk → embed → store → retrieve → augment → generate → evaluate**, plus **hybrid search** (BM25 keyword + vector), **metadata filters**, **reranking** and **Hybrid RAG** (text + a SQL table).

* Python 3.10+, **standard library only**, CPU only, runs offline, no API key.
* One SQLite file does the storing: a normal table for text, metadata and vectors, and an **FTS5** index for BM25 keyword search.
* The data is the help centre of **SkyLocker**, a made-up cloud storage app (`data/`: markdown, HTML, CSV and TXT files, two app versions, one internal-only page).
* The embedding model, reranker and LLM are small **stand-ins** so it runs anywhere. Each file says what to plug in for real.

| Step | File | What it shows | Run |
|---|---|---|---|
| 1 Load | `load.py` | markdown front matter, HTML without menus/scripts, CSV rows as sentences, metadata on every document | `python load.py` |
| 2 Chunk | `chunk.py` | split on headings, keep the title path, token cap with 1-sentence overlap, stable ids + hashes | `python chunk.py` |
| 3 Embed | `embed.py` | text → unit vector, cosine similarity (toy model) | `python embed.py` |
| 4 Store | `store.py` | SQLite table + FTS5 index, incremental upsert by hash, deletes removed pages | `python store.py` |
| 5 Retrieve | `retrieve.py` | vector search, BM25 keyword search, hybrid with Reciprocal Rank Fusion, metadata filters inside both searches | `python retrieve.py` |
| Rerank | `rerank.py` | two-stage retrieval: wide net, then re-order with a cross-encoder stand-in | `python rerank.py` |
| 6 Augment | `augment.py` | numbered context with sources and dates, token budget, rules + "I don't know" | `python augment.py` |
| 7 Generate | `generate.py` | real LLM through an OpenAI-compatible API, or an offline stand-in that cites sources | `python generate.py` |
| Hybrid RAG | `hybrid_rag.py` | route a question to a SQL table, to text search, or both | `python hybrid_rag.py` |
| Pipeline | `rag.py` | the whole thing in one class: `ingest()` and `ask()` | `python rag.py "your question"` |
| 8 Evaluate | `evaluate.py` | 12 golden questions × 5 setups: hit@3, MRR, correct, leaks, stale | `python evaluate.py` |
| Demo | `demo.py` | ingest, 3 real questions, a doc changes, re-ingest only that, evaluate | `python demo.py` |

Tested output (Python 3.13, Linux, CPU): `run_output.txt`. Timings change from machine to machine.

## Results on the golden set (real output, tiny sample)

| setup | hit@3 | MRR | correct | leaks | stale |
|---|---|---|---|---|---|
| vector only | 0.83 | 0.83 | 0.83 | 1 | 2 |
| keyword only | 0.92 | 0.86 | 0.83 | 1 | 4 |
| hybrid | 0.92 | 0.88 | 0.83 | 1 | 3 |
| hybrid + filters | 1.00 | 0.92 | 0.83 | 0 | 0 |
| + rerank | 1.00 | 1.00 | 1.00 | 0 | 0 |

12 questions is a teaching sample. Use hundreds of real questions before you trust a number.

## Use a real LLM (optional)

Copy `.env.example` values into your shell. For a free local model with Ollama:

```bash
export LLM_BASE_URL=http://localhost:11434/v1
export LLM_MODEL=llama3.2
python rag.py "How long does a share link last?"
```

## Make it production-grade

Keep the same function shapes and swap the insides:
* `load.py`: add PDF (pypdf), Word and web loaders; keep metadata on every document.
* `embed()`: a real embedding model (for example a sentence-transformers model) or an embeddings API; cache vectors by chunk hash.
* `store.py`: a vector database with an ANN index (HNSW) and a keyword index, or Postgres with pgvector + full-text search; keep the metadata columns for filters.
* `rerank()`: a cross-encoder reranker (for example a BGE or ms-marco model) or a rerank API.
* `route()` in `hybrid_rag.py`: an LLM tool call that picks the source; keep SQL queries fixed and parameterised.
* `evaluate.py`: more questions, an LLM judge for faithfulness checked against human labels, and run it in CI on every change.
