"""chacha20poly1305.py: the AEAD cipher from RFC 8439, pure Python, for teaching only.

Symmetric ciphers like this are NOT broken by quantum computers (Grover only halves the
security level, and 256-bit keys keep a big margin). pq_tls_check.py uses it to decrypt the
server's first encrypted TLS 1.3 message, which proves our hybrid key exchange really worked.
"""
import struct

M32 = 0xffffffff


def _rotl(v, c): return ((v << c) & M32) | (v >> (32 - c))


def _qr(s, a, b, c, d):
    s[a] = (s[a] + s[b]) & M32; s[d] = _rotl(s[d] ^ s[a], 16)
    s[c] = (s[c] + s[d]) & M32; s[b] = _rotl(s[b] ^ s[c], 12)
    s[a] = (s[a] + s[b]) & M32; s[d] = _rotl(s[d] ^ s[a], 8)
    s[c] = (s[c] + s[d]) & M32; s[b] = _rotl(s[b] ^ s[c], 7)


def _block(key, counter, nonce):
    st = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574] + list(struct.unpack('<8I', key)) + [counter] + list(struct.unpack('<3I', nonce))
    w = st[:]
    for _ in range(10):
        _qr(w, 0, 4, 8, 12); _qr(w, 1, 5, 9, 13); _qr(w, 2, 6, 10, 14); _qr(w, 3, 7, 11, 15)
        _qr(w, 0, 5, 10, 15); _qr(w, 1, 6, 11, 12); _qr(w, 2, 7, 8, 13); _qr(w, 3, 4, 9, 14)
    return struct.pack('<16I', *[(x + y) & M32 for x, y in zip(w, st)])


def _xor(key, counter, nonce, data):
    out = bytearray()
    for i in range(0, len(data), 64):
        ks = _block(key, counter + i // 64, nonce)
        out += bytes(a ^ b for a, b in zip(data[i:i + 64], ks))
    return bytes(out)


def _poly1305(key, msg):
    r = int.from_bytes(key[:16], 'little') & 0x0ffffffc0ffffffc0ffffffc0fffffff
    s, acc, p = int.from_bytes(key[16:], 'little'), 0, (1 << 130) - 5
    for i in range(0, len(msg), 16):
        n = int.from_bytes(msg[i:i + 16] + b'\x01', 'little')
        acc = (acc + n) * r % p
    return ((acc + s) & ((1 << 128) - 1)).to_bytes(16, 'little')


def _pad16(b): return b'\x00' * (-len(b) % 16)


def _tag(key, nonce, aad, ct):
    otk = _block(key, 0, nonce)[:32]
    return _poly1305(otk, aad + _pad16(aad) + ct + _pad16(ct) + struct.pack('<QQ', len(aad), len(ct)))


def encrypt(key, nonce, plaintext, aad=b''):
    ct = _xor(key, 1, nonce, plaintext)
    return ct + _tag(key, nonce, aad, ct)


def decrypt(key, nonce, data, aad=b''):
    ct, tag = data[:-16], data[-16:]
    if _tag(key, nonce, aad, ct) != tag:
        raise ValueError('authentication failed: wrong key or tampered data')
    return _xor(key, 1, nonce, ct)
