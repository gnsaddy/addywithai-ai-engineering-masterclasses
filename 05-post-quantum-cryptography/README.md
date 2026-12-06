# Learn Post-Quantum Cryptography: code

Code for the masterclass **Learn Post-Quantum Cryptography: ML-KEM, Hybrid TLS + a Real Demo** (@addywithai, AI Engineering: Production Masterclasses).

Everything is **pure Python, standard library only** (Python 3.10+). No packages, no API keys, CPU only.

> **Teaching code.** `mlkem768.py`, `x25519.py` and `chacha20poly1305.py` are written to be read, not to protect real data (slow, not constant-time, not audited). In real systems use a vetted library: OpenSSL 3.5+, BoringSSL, liboqs, Go `crypto/mlkem`, or your platform's TLS stack.

## Files

| File | What it does |
|---|---|
| `mlkem768.py` | ML-KEM-768 (NIST FIPS 203) from scratch: NTT, sampling, K-PKE, KeyGen / Encaps / Decaps with implicit rejection |
| `x25519.py` | X25519 key exchange (RFC 7748), the classical half of the hybrid |
| `chacha20poly1305.py` | ChaCha20-Poly1305 AEAD (RFC 8439), used to prove the TLS handshake worked |
| `kem_demo.py` | Alice and Bob agree on a key with ML-KEM-768; sizes, timings, tamper test |
| `hybrid_demo.py` | Why hybrid key exchange stays safe if either half is broken |
| `crypto_inventory.py` | Migration step 1: find quantum-weak crypto in a project + Mosca's rule |
| `sample_app/` | A made-up app (MediVault) for the inventory scan (config + example code, not run) |
| `pq_tls_check.py` | **Final demo:** does a website use hybrid post-quantum TLS (X25519MLKEM768)? |
| `run_output.txt` | Real output from our run |

## Run

```bash
python kem_demo.py
python hybrid_demo.py
python crypto_inventory.py sample_app
python pq_tls_check.py cloudflare.com google.com example.org github.com wikipedia.org
```

## How pq_tls_check.py works

1. Makes a fresh ML-KEM-768 key pair and an X25519 key pair.
2. Sends one TLS 1.3 ClientHello that offers `X25519MLKEM768` (code point `0x11EC`) first and plain `X25519` as a fallback, with a 1216-byte hybrid key share (1184 ML-KEM + 32 X25519).
3. Reads the ServerHello:
   * the server picks the hybrid → it sends 1120 bytes (1088-byte ML-KEM ciphertext + 32-byte X25519 key). We decapsulate, run X25519, join the two secrets (ML-KEM first), run the TLS 1.3 key schedule (HKDF-SHA256) and decrypt the server's first encrypted message (EncryptedExtensions). If that decrypts, our post-quantum key exchange really matched the server's.
   * the server sends a HelloRetryRequest for X25519 → it only does classical key exchange.
4. Closes the connection. It never sends application data.

It offers only the ChaCha20-Poly1305 cipher suite (to keep the teaching code small), so a few servers refuse the hello; that is a limit of this script, not of the server. Results change as sites upgrade.

**Defensive use only:** check public sites or servers you own. It is one normal handshake, the same thing a browser does.

## On your own servers (not run in the video)

* OpenSSL 3.5+ offers and prefers `X25519MLKEM768` by default; servers built on it (nginx, HAProxy, etc.) get hybrid key exchange after an upgrade.
* Chrome, Firefox, Safari and Cloudflare already use it. In Chrome, DevTools → Security shows the key exchange of the page.

## Sources

NIST FIPS 203 / 204 / 205 (Aug 2024), NIST IR 8547 (RSA/ECC deprecated after 2030, disallowed after 2035), OpenSSL 3.5 release notes, Chromium (ML-KEM hybrid `0x11EC`), Cloudflare blog "PQ is still safe" (Dec 2026), Trail of Bits (1 Dec 2026), Reuters (30 Nov 2026), Joshi et al., "From Pre-Quantum to Post-Quantum RSA", NISS 2023 (ACM).
