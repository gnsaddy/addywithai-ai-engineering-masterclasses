# Learn Why Big Tech Is Rewriting in Rust: code

Code for the masterclass "Learn Why Big Tech Is Rewriting in Rust" (AI Engineering: Production Masterclasses, @addywithai).
Everything runs on a normal laptop CPU. No API keys, no pip packages, no Rust crates.

## Setup
1. Python 3.9+.
2. Rust stable from https://rustup.rs (we used rustc 1.97.0).

## 1. The compiler stops memory bugs (meant to FAIL)
```
cd rust
rustc borrow.rs      # error E0505: use after free is refused
rustc race.rs        # errors E0373/E0503/E0502: data race is refused
```

## 2. Safe sharing between threads
```
rustc -O race_fixed.rs && ./race_fixed     # hits = 4000 (Windows: race_fixed.exe)
```

## 3. Memory safe is not bug free
```
rustc -O features.rs && ./features
```
The handled error keeps the last good config; the `unwrap()` on the same bad file panics (exit code 101).

## 4. Demo: rewrite only the hot path
```
cd ..
python make_logs.py                                                  # 2,000,000 fake log lines (made up)
rustc -O --crate-type cdylib --crate-name fastlog fastlog/src/lib.rs # builds libfastlog.so / fastlog.dll / libfastlog.dylib
python demo.py
```
`analyze.py` is the pure Python scan. `fastlog/src/lib.rs` is the same scan in Rust with a C interface, loaded from Python with `ctypes`.
Real projects usually use PyO3 + maturin for this bridge; ctypes keeps the demo dependency free.
Speed-ups depend on your machine (we saw 5.4x to 6.0x). See `run_output.txt`.
