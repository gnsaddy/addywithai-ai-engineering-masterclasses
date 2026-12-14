# generate.py: step 7, GENERATE. Send the prompt to an LLM.
# If LLM_BASE_URL is set, call any OpenAI-compatible chat API (for example a free local model
# in Ollama: http://localhost:11434/v1). If not, a stand-in picks sentences from the context
# and cites them, so everything runs offline with no API key.
import json, os, re, urllib.request
from embed import features

def llm(prompt):
    body = {"model": os.environ.get("LLM_MODEL", "llama3.2"), "temperature": 0,
            "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request(os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json",
        "Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "none")})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()

def stand_in(prompt):                # greedy: pick context chunks that cover the question, cite them
    question = prompt.split("Question: ")[1].split("\nAnswer:")[0]
    want = {f for f, _ in features(question)
            if not re.fullmatch(r"w:[#-]+", f)}          # bare numbers prove nothing
    picked, covered = [], set()
    for n, line in re.findall(r"\[(\d+)\] \(.*?, updated [^)]*\) (.*)", prompt):
        new = ({f for f, _ in features(line)} & want) - covered
        if len(new) >= 2 or (new and not picked and len(want) <= 2):
            picked.append(f"{line.split(': ', 1)[-1]} [{n}]"); covered |= new
    return " ".join(picked[:2]) or "I don't know based on the SkyLocker help docs."

def generate(prompt):
    return llm(prompt) if os.environ.get("LLM_BASE_URL") else stand_in(prompt)

if __name__ == "__main__":
    from augment import build_prompt
    ctx = [{"source": "sharing-v5.md", "updated": "2026-09-01",
            "text": "Share links > Link expiry: Share links last 30 days by default. "
                    "Pro users can set a link to never expire."}]
    print(generate(build_prompt("How long does a share link last?", ctx)[0]))
    print(generate(build_prompt("Can I pay with Bitcoin?", ctx)[0]))
