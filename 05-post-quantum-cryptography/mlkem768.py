"""mlkem768.py: a TEACHING version of ML-KEM-768 (NIST FIPS 203), pure Python, standard library only.

Read it to learn how ML-KEM works. Do NOT use it to protect real data: it is slow and not
constant-time. In real apps use a vetted library (OpenSSL 3.5+, BoringSSL, liboqs, Go crypto/mlkem).

Sizes match FIPS 203 for ML-KEM-768: encapsulation key 1184 bytes, ciphertext 1088 bytes,
shared secret 32 bytes. pq_tls_check.py uses this file in a real TLS 1.3 handshake with
X25519MLKEM768, which is how we tested it against real servers.
"""
import hashlib, os

Q, N, K = 3329, 256, 3              # modulus, polynomial size, module rank (k = 3 -> ML-KEM-768)
ETA1, ETA2, DU, DV = 2, 2, 10, 4    # noise size and compression bits for ML-KEM-768


def bitrev7(i):
    return int(f'{i:07b}'[::-1], 2)


ZETAS = [pow(17, bitrev7(i), Q) for i in range(128)]           # 17 is a 256th root of unity mod q
GAMMAS = [pow(17, 2 * bitrev7(i) + 1, Q) for i in range(128)]


# ---------- hashing helpers (FIPS 203 section 4.1)
def G(b):  h = hashlib.sha3_512(b).digest(); return h[:32], h[32:]
def H(b):  return hashlib.sha3_256(b).digest()
def J(b):  return hashlib.shake_256(b).digest(32)
def PRF(eta, s, n): return hashlib.shake_256(s + bytes([n])).digest(64 * eta)


# ---------- encoding
def byte_encode(f, d):
    m = Q if d == 12 else 1 << d
    bits = 0
    for i, a in enumerate(f):
        bits |= (a % m) << (i * d)
    return bits.to_bytes(32 * d, 'little')


def byte_decode(b, d):
    m = Q if d == 12 else 1 << d
    x = int.from_bytes(b, 'little')
    mask = (1 << d) - 1
    return [((x >> (i * d)) & mask) % m for i in range(N)]


def compress(f, d):   return [((x << d) + Q // 2) // Q % (1 << d) for x in f]
def decompress(f, d): return [(x * Q + (1 << (d - 1))) >> d for x in f]


# ---------- sampling
def sample_ntt(seed):
    """Uniform polynomial in NTT form from SHAKE128 (rejection sampling)."""
    xof = hashlib.shake_128(seed).digest(840)   # enough bytes for 256 coefficients in practice
    out, i = [], 0
    while len(out) < N:
        if i + 3 > len(xof):
            xof = hashlib.shake_128(seed).digest(len(xof) * 2)
        c0, c1, c2 = xof[i], xof[i + 1], xof[i + 2]
        d1, d2 = c0 + 256 * (c1 & 15), (c1 >> 4) + 16 * c2
        if d1 < Q: out.append(d1)
        if d2 < Q and len(out) < N: out.append(d2)
        i += 3
    return out


def sample_cbd(b, eta):
    """Small 'noise' polynomial: each coefficient is in [-eta, eta]."""
    bits = int.from_bytes(b, 'little')
    f = []
    for i in range(N):
        x = sum((bits >> (2 * i * eta + j)) & 1 for j in range(eta))
        y = sum((bits >> (2 * i * eta + eta + j)) & 1 for j in range(eta))
        f.append((x - y) % Q)
    return f


# ---------- number theoretic transform (fast polynomial multiply)
def ntt(f):
    f, k, ln = f[:], 1, 128
    while ln >= 2:
        for start in range(0, N, 2 * ln):
            z = ZETAS[k]; k += 1
            for j in range(start, start + ln):
                t = z * f[j + ln] % Q
                f[j + ln] = (f[j] - t) % Q
                f[j] = (f[j] + t) % Q
        ln //= 2
    return f


def intt(f):
    f, k, ln = f[:], 127, 2
    while ln <= 128:
        for start in range(0, N, 2 * ln):
            z = ZETAS[k]; k -= 1
            for j in range(start, start + ln):
                t = f[j]
                f[j] = (t + f[j + ln]) % Q
                f[j + ln] = z * (f[j + ln] - t) % Q
        ln *= 2
    return [x * 3303 % Q for x in f]            # 3303 = 128^-1 mod q


def mul_ntt(f, g):
    h = [0] * N
    for i in range(128):
        a0, a1, b0, b1 = f[2 * i], f[2 * i + 1], g[2 * i], g[2 * i + 1]
        h[2 * i] = (a0 * b0 + a1 * b1 * GAMMAS[i]) % Q
        h[2 * i + 1] = (a0 * b1 + a1 * b0) % Q
    return h


def add(f, g): return [(a + b) % Q for a, b in zip(f, g)]
def sub(f, g): return [(a - b) % Q for a, b in zip(f, g)]


def matrix(rho):
    return [[sample_ntt(rho + bytes([j, i])) for j in range(K)] for i in range(K)]


# ---------- K-PKE: the inner public key encryption (FIPS 203 section 5)
def pke_keygen(d):
    rho, sigma = G(d + bytes([K]))
    A = matrix(rho)
    s = [ntt(sample_cbd(PRF(ETA1, sigma, i), ETA1)) for i in range(K)]
    e = [ntt(sample_cbd(PRF(ETA1, sigma, K + i), ETA1)) for i in range(K)]
    t = [e[i] for i in range(K)]
    for i in range(K):
        for j in range(K):
            t[i] = add(t[i], mul_ntt(A[i][j], s[j]))  # t = A*s + e (lattice puzzle)
    ek = b''.join(byte_encode(x, 12) for x in t) + rho
    dk = b''.join(byte_encode(x, 12) for x in s)
    return ek, dk


def pke_encrypt(ek, m, r):
    t = [byte_decode(ek[384 * i:384 * (i + 1)], 12) for i in range(K)]
    A = matrix(ek[384 * K:])
    y = [ntt(sample_cbd(PRF(ETA1, r, i), ETA1)) for i in range(K)]
    e1 = [sample_cbd(PRF(ETA2, r, K + i), ETA2) for i in range(K)]
    e2 = sample_cbd(PRF(ETA2, r, 2 * K), ETA2)
    u = []
    for i in range(K):
        acc = [0] * N
        for j in range(K):
            acc = add(acc, mul_ntt(A[j][i], y[j]))        # A transposed
        u.append(add(intt(acc), e1[i]))
    acc = [0] * N
    for j in range(K):
        acc = add(acc, mul_ntt(t[j], y[j]))
    mu = decompress(byte_decode(m, 1), 1)                 # each message bit -> 0 or ~q/2
    v = add(add(intt(acc), e2), mu)
    c1 = b''.join(byte_encode(compress(x, DU), DU) for x in u)
    c2 = byte_encode(compress(v, DV), DV)
    return c1 + c2


def pke_decrypt(dk, c):
    u = [decompress(byte_decode(c[320 * i:320 * (i + 1)], DU), DU) for i in range(K)]
    v = decompress(byte_decode(c[320 * K:], DV), DV)
    s = [byte_decode(dk[384 * i:384 * (i + 1)], 12) for i in range(K)]
    acc = [0] * N
    for i in range(K):
        acc = add(acc, mul_ntt(s[i], ntt(u[i])))
    w = sub(v, intt(acc))                                 # noise cancels, message bits remain
    return byte_encode(compress(w, 1), 1)


# ---------- ML-KEM-768 (FIPS 203 section 7)
def keygen():
    """Returns (encapsulation key = public, decapsulation key = private)."""
    d, z = os.urandom(32), os.urandom(32)
    ek, dk_pke = pke_keygen(d)
    return ek, dk_pke + ek + H(ek) + z


def encaps(ek):
    """Sender: make a fresh shared secret and a ciphertext that carries it."""
    m = os.urandom(32)
    key, r = G(m + H(ek))
    return key, pke_encrypt(ek, m, r)


def decaps(dk, c):
    """Receiver: recover the shared secret. A tampered ciphertext gives a random-looking key."""
    dk_pke, ek, h, z = dk[:384 * K], dk[384 * K:768 * K + 32], dk[768 * K + 32:768 * K + 64], dk[768 * K + 64:]
    m2 = pke_decrypt(dk_pke, c)
    key, r = G(m2 + h)
    if pke_encrypt(ek, m2, r) != c:                       # re-encrypt check (implicit rejection)
        return J(z + c)
    return key
