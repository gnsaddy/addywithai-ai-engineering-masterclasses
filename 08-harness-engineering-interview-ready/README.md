# Harness Engineering, Interview Ready (code)

Code for the masterclass **"Learn Harness Engineering: 8 Layers Interviewers Ask About"** from
the YouTube playlist *AI Engineering: Production Masterclasses* (@addywithai).

The running example is **ChaiCart** (a made-up tea shop) and its support agent. The model is a
**stand-in** (`fake_llm.py`): rule-based, no API key, no network, and gullible on purpose, so you
can see the harness (not the model) keep the agent safe. Every file runs on a normal laptop CPU.

| File | Harness layer | Run it |
|---|---|---|
| `harness.py` | 1. Agent execution loop (stop rules, loop detection, errors as observations) | `python harness.py` |
| `context.py` | 2. Context management (token budget, pin + compact vs front-cut) | `python context.py` |
| `tools.py` | 3. Tools and skills (typed schemas, actionable errors, skills on demand) | `python tools.py` |
| `sandbox.py` | 4. Execution environment and sandboxing (separate process, time limit, no secrets) | `python sandbox.py` |
| `state.py` | 5. Memory, state and checkpointing (atomic checkpoints, idempotency keys, memory write policy) | `python state.py` |
| `evals.py` | 6. Evaluation and feedback loop (outcome + trajectory checks, trials, CI gate) | `python evals.py` |
| `guards.py` | 7. Safety and security (auth, authorization, tool permissions, human in the loop, injection fence, output redaction) | `python guards.py` |
| `observe.py` | 8. Observability and cost (spans, tokens, cost, budget stop, model routing) | `python observe.py` |
| `demo.py` | Everything together: injection blocked, crash + resume, trace, eval gate | `python demo.py` |
| `shop.py`, `fake_llm.py` | Made-up data and the stand-in model | |

## Run
```
python demo.py
```
Plain Python 3.10+ standard library. No installs, no API key. `run_output.txt` has the real output.

## Notes
- Prices in `observe.py` are **example numbers**, not any provider's real price list.
- `sandbox.py` shows only the first sandbox layer (a separate process). Real agents that run
  untrusted code add a container or microVM, no network by default, a read-only file system and
  CPU / memory limits.
- Teaching code: keep the ideas, harden before production.
