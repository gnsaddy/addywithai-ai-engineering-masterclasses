"""Section 4: execution environment and sandboxing. Never exec() model-written
code inside your own process. Layer 1 (shown here): a separate Python process
in an empty temp folder, isolated mode, no secrets in its environment, a time
limit and an output cap. Production adds layers: a container or microVM, no
network by default, a read-only file system and CPU / memory limits."""
import os
import subprocess
import sys
import tempfile


def run_python(code, timeout=2.0, max_out=300):
    env = {"PATH": os.defpath}                       # no API keys, no tokens
    if os.name == "nt":
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
    with tempfile.TemporaryDirectory() as work:      # throw-away folder
        path = os.path.join(work, "job.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code)
        try:
            p = subprocess.run([sys.executable, "-I", path], cwd=work, env=env,
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"killed after {timeout}s (time limit)"}
    out = (p.stdout + p.stderr).strip()
    if len(out) > max_out:
        out = out[:max_out] + f" ...[cut {len(out) - max_out} chars]"
    return {"ok": p.returncode == 0, "output": out}


if __name__ == "__main__":
    os.environ["CHAICART_API_KEY"] = "sk-demo-not-real"      # a secret in OUR process
    jobs = {"normal job": "print(sum(range(1, 101)))",
            "infinite loop": "while True: pass",
            "steal a secret": "import os; print(os.environ.get('CHAICART_API_KEY'))",
            "flood output": "print('x' * 1_000_000)",
            "look around": "import os; print(os.listdir('.'))"}
    for name, code in jobs.items():
        r = run_python(code)
        shown = r.get("output", r.get("error"))
        if len(shown) > 60:
            shown = shown[:10] + "..." + shown[-24:]
        print(f"{name:15} ok={str(r['ok']):5} -> {shown}")
