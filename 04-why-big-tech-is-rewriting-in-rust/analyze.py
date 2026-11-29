# analyze.py: the slow part, in pure Python.
# Count errors (status 500) and slow calls (latency over 500 ms).

def scan(data: bytes):
    errors = slow = 0
    for line in data.split(b"\n"):
        parts = line.split(b" ")
        if len(parts) < 5:
            continue
        if parts[3] == b"500":
            errors += 1
        if int(parts[4]) > 500:
            slow += 1
    return errors, slow
