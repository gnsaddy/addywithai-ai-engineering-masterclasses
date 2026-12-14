# AI Engineering Masterclasses: code for every masterclass

Python code for **AI Engineering: Production Masterclasses** by **@addywithai**. Each folder is a standalone masterclass and has its own `README.md`.

## How to run any masterclass

```bash
cd <folder>
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt   # if the folder has one
cp .env.example .env              # only if the folder has one, then paste your own key
```

Then follow the run steps in that folder's `README.md`. Never commit your `.env` file; it is already in `.gitignore`.

Python 3.10 or newer.

## Masterclasses

| # | Masterclass | What it covers | Code |
|---|---|---|---|
| 1 | Learn Designing Scalable RAG Pipelines | Chunking, search, re-ranking, generation, evals and scaling a RAG pipeline (stdlib Python, CPU only) | [01-designing-scalable-rag-pipelines](01-designing-scalable-rag-pipelines) |
| 2 | Learn Enterprise AI Agents | Identity, permission-aware search, safe tool calls with approval + idempotency, retries, evals and an end-to-end demo (stdlib Python, CPU only) | [02-enterprise-ai-agents](02-enterprise-ai-agents) |
| 3 | Learn Agent Evals and CI Gates | Trajectory evals, calibrated LLM judge and a CI gate that blocks bad prompt/model changes (stdlib Python, CPU only) | [03-agent-evals-and-ci-gates](03-agent-evals-and-ci-gates) |
| 4 | Learn Why Big Tech Is Rewriting in Rust: 7 Real Rewrites + Demo | Rust borrow checker + data race demos, an unwrap() outage rebuilt, and a Python hot path rewritten in Rust (ctypes, std only). | [04-why-big-tech-is-rewriting-in-rust](04-why-big-tech-is-rewriting-in-rust) |
| 5 | Learn Post-Quantum Cryptography: ML-KEM, Hybrid TLS + Python Demo | Pure-Python ML-KEM-768, hybrid key exchange, a crypto inventory with Mosca's rule, and a real X25519MLKEM768 TLS 1.3 check of public sites (stdlib only) | [05-post-quantum-cryptography](05-post-quantum-cryptography) |
| 7 | Build a RAG Pipeline Step by Step | Hybrid search, metadata filters, reranking, Hybrid RAG, evaluation (Python stdlib + SQLite FTS5, runs offline) | [07-build-a-rag-pipeline-step-by-step](07-build-a-rag-pipeline-step-by-step) |
| 8 | Learn Harness Engineering: 8 Layers Interviewers Test (Interview Ready) | ChaiCart support agent harness: loop, context, tools, sandbox, checkpoints, evals, guardrails, tracing + cost (stdlib only) | [08-harness-engineering-interview-ready](08-harness-engineering-interview-ready) |
