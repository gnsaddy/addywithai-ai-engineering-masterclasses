# embed.py: step 3, EMBED. Text -> a list of numbers (a vector) that captures meaning.
# TOY embedding so the demo runs offline. In production call a real embedding model
# (a sentence-transformers model, or an embeddings API) and keep this same function shape.
import hashlib, math, re

DIM = 256
STOP = set("a an the is are do does i my me to of in on for and or can how what when it its with"
           " be by you your this that get will need".split())
MEANING = {                          # stand-in for what a real model learns: words that mean the same
    "refund": "money", "refunds": "money", "refunded": "money", "money": "money", "back": "money",
    "expire": "expire", "expiry": "expire", "last": "expire", "lasts": "expire",
    "stops": "expire", "valid": "expire",
    "link": "link", "links": "link", "url": "link", "share": "share", "send": "share",
    "storage": "space", "space": "space", "full": "space", "gb": "space",
    "lock": "password", "password": "password", "protect": "password",
    "phone": "device", "phones": "device", "device": "device", "devices": "device",
    "mobile": "device",
    "lost": "lost", "stolen": "lost", "lose": "lost",
    "price": "price", "cost": "price", "costs": "price", "rs": "price", "pay": "price",
    "payment": "price",
    "plan": "plan", "plans": "plan", "subscription": "plan", "cancel": "cancel", "quit": "cancel",
    "offline": "offline", "internet": "offline", "conflict": "conflict", "clash": "conflict",
    "code": "code", "codes": "code", "otp": "code", "login": "login", "log": "login",
}

def words(text):
    return [w for w in re.findall(r"[a-z0-9-]+", text.lower()) if w not in STOP]

def features(text):                  # meaning ids + word ids; numbers lose their exact value
    out = []
    for w in words(text):
        if any(ch.isdigit() for ch in w): w = re.sub(r"\d", "#", w)   # SL-5031 looks like SL-4012
        out.append(("m:" + MEANING[w], 1.0) if w in MEANING else ("w:" + w, 0.5))
    return out

def embed(text):
    v = [0.0] * DIM
    for f, weight in features(text):
        v[int(hashlib.md5(f.encode()).hexdigest(), 16) % DIM] += weight
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]        # unit length, so dot product = cosine similarity

def cosine(a, b):
    return sum(x * y for x, y in zip(a, b))

if __name__ == "__main__":
    q = embed("When do I get my money back?")
    for t in ["Yearly plans get a full refund within 14 days.", "Share links last 30 days by default."]:
        print(f"{cosine(q, embed(t)):.2f}  {t}")
    sim = cosine(embed("SL-5031"), embed("SL-4012"))
    print(f"{sim:.2f}  SL-5031 vs SL-4012 (vectors blur exact codes)")
