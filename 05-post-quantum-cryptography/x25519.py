"""x25519.py: classic elliptic-curve key exchange (RFC 7748), pure Python, for teaching only.

This is the "classical" half of the hybrid X25519MLKEM768. A big enough quantum computer
running Shor's algorithm could break it, which is why we pair it with ML-KEM.
"""
import os

P = 2 ** 255 - 19
A24 = 121665


def _clamp(k):
    k = bytearray(k)
    k[0] &= 248; k[31] &= 127; k[31] |= 64
    return int.from_bytes(k, 'little')


def x25519(scalar, u_bytes):
    k = _clamp(scalar)
    u = int.from_bytes(u_bytes, 'little') & ((1 << 255) - 1)
    x1, x2, z2, x3, z3, swap = u, 1, 0, u, 1, 0
    for t in reversed(range(255)):                     # Montgomery ladder
        bit = (k >> t) & 1
        swap ^= bit
        if swap: x2, x3, z2, z3 = x3, x2, z3, z2
        swap = bit
        a, b = (x2 + z2) % P, (x2 - z2) % P
        aa, bb = a * a % P, b * b % P
        e = (aa - bb) % P
        c, d = (x3 + z3) % P, (x3 - z3) % P
        da, cb = d * a % P, c * b % P
        x3, z3 = (da + cb) ** 2 % P, x1 * (da - cb) ** 2 % P
        x2, z2 = aa * bb % P, e * (aa + A24 * e) % P
    if swap: x2, z2 = x3, z3
    return (x2 * pow(z2, P - 2, P) % P).to_bytes(32, 'little')


def keypair():
    sk = os.urandom(32)
    return sk, x25519(sk, (9).to_bytes(32, 'little'))   # 9 = the curve's base point
