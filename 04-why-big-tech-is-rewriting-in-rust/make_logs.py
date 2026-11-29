# make_logs.py: write a fake API access log for the demo (made-up data).
# Each line: time, user, route, status, latency_ms
import random

ROUTES = ["/chat", "/embed", "/search", "/upload", "/health"]
STATUS = [200] * 90 + [429] * 5 + [500] * 3 + [404] * 2

def main(path="access.log", n=2_000_000, seed=7):
    rng = random.Random(seed)
    with open(path, "w") as f:
        for i in range(n):
            f.write(f"{i} u{rng.randint(1, 5000)} {rng.choice(ROUTES)} "
                    f"{rng.choice(STATUS)} {rng.randint(5, 900)}\n")
    print(f"wrote {n:,} lines to {path}")

if __name__ == "__main__":
    main()
