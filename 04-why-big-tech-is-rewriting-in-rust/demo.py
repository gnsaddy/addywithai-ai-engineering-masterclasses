# demo.py: rewrite only the hot path. Python stays the app, Rust runs the loop.
# Run: python make_logs.py, build fastlog (see README), then python demo.py
import ctypes, os, sys, time
from analyze import scan

NAMES = {"win32": "fastlog.dll", "darwin": "libfastlog.dylib"}
LIB = NAMES.get(sys.platform, "libfastlog.so")

def rust_scan(data: bytes):
    lib = ctypes.CDLL(os.path.abspath(LIB))
    out = (ctypes.c_uint64 * 2)()
    lib.scan(data, len(data), out)
    return out[0], out[1]

def timed(name, fn, data):
    t = time.perf_counter()
    result = fn(data)
    ms = (time.perf_counter() - t) * 1000
    print(f"{name:<8} errors={result[0]:,} slow={result[1]:,}  {ms:,.0f} ms")
    return result, ms

data = open("access.log", "rb").read()
lines = data.count(b"\n")
print(f"log: {lines:,} lines, {len(data) / 1e6:.0f} MB")
py, py_ms = timed("python", scan, data)
rs, rs_ms = timed("rust", rust_scan, data)
print("same answer:", py == rs)
print(f"speed-up: {py_ms / rs_ms:.1f}x on this machine")
