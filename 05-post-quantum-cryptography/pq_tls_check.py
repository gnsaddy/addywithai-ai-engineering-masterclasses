"""pq_tls_check.py: does a website use HYBRID post-quantum TLS (X25519MLKEM768)?

Read-only and defensive: it sends ONE normal TLS 1.3 hello, reads the server's answer and
closes. It offers X25519MLKEM768 first and plain X25519 as a fallback, then reports which one
the server picked. When the server picks the hybrid, we finish the key exchange with our own
pure-Python ML-KEM + X25519 and decrypt the server's first encrypted message to prove it.

Usage: python pq_tls_check.py cloudflare.com google.com example.org
Check only public sites or servers you own. Standard library only.
"""
import hashlib, hmac, os, socket, struct, sys, time
import mlkem768, x25519, chacha20poly1305 as aead

HYBRID, X25519, CHACHA = 0x11EC, 0x001D, 0x1303          # IANA code points
NAMES = {HYBRID: 'X25519MLKEM768', X25519: 'X25519', 0x0017: 'secp256r1'}
HRR = bytes.fromhex('cf21ad74e59a6111be1d8c021e65b891c2a211167abb8c5e079e09e2c8a8339c')


def u16(n): return struct.pack('>H', n)
def vec16(b): return u16(len(b)) + b
def ext(t, body): return u16(t) + vec16(body)


def client_hello(host, share):
    exts = (ext(0x0000, vec16(b'\x00' + vec16(host.encode())))               # server name (SNI)
            + ext(0x000a, vec16(u16(HYBRID) + u16(X25519)))                   # groups we support
            + ext(0x000d, vec16(b''.join(u16(s) for s in (0x0403, 0x0804, 0x0401, 0x0503, 0x0805, 0x0501, 0x0806, 0x0601))))
            + ext(0x002b, b'\x02\x03\x04')                                    # TLS 1.3 only
            + ext(0x0033, vec16(u16(HYBRID) + vec16(share))))                 # our hybrid key share
    body = b'\x03\x03' + os.urandom(32) + b'\x20' + os.urandom(32) + vec16(u16(CHACHA)) + b'\x01\x00' + vec16(exts)
    return b'\x01' + len(body).to_bytes(3, 'big') + body


def read_record(sock):
    head = recv_exact(sock, 5)
    return head, recv_exact(sock, struct.unpack('>H', head[3:5])[0])


def recv_exact(sock, n):
    buf = b''
    while len(buf) < n:
        part = sock.recv(n - len(buf))
        if not part: raise ConnectionError('server closed the connection')
        buf += part
    return buf


def parse_server_hello(msg):
    rnd, p = msg[6:38], 38
    p += 1 + msg[p]                                    # session id
    suite = struct.unpack('>H', msg[p:p + 2])[0]; p += 3
    end, p = p + 2 + struct.unpack('>H', msg[p:p + 2])[0], p + 2
    group, key = None, b''
    while p < end:
        t, n = struct.unpack('>HH', msg[p:p + 4]); body = msg[p + 4:p + 4 + n]; p += 4 + n
        if t == 0x0033:
            group = struct.unpack('>H', body[:2])[0]
            key = body[4:] if len(body) > 2 else b''
    return rnd == HRR, suite, group, key


def hkdf_label(secret, label, ctx, n):
    full = b'tls13 ' + label.encode()
    info = u16(n) + bytes([len(full)]) + full + bytes([len(ctx)]) + ctx
    out, t, i = b'', b'', 1
    while len(out) < n:
        t = hmac.new(secret, t + info + bytes([i]), hashlib.sha256).digest(); out += t; i += 1
    return out[:n]


def server_handshake_keys(shared, transcript):
    early = hmac.new(b'\x00' * 32, b'\x00' * 32, hashlib.sha256).digest()
    derived = hkdf_label(early, 'derived', hashlib.sha256(b'').digest(), 32)
    hs = hmac.new(derived, shared, hashlib.sha256).digest()
    s_hs = hkdf_label(hs, 's hs traffic', hashlib.sha256(transcript).digest(), 32)
    return hkdf_label(s_hs, 'key', b'', 32), hkdf_label(s_hs, 'iv', b'', 12)


def check(host, port=443):
    ek, dk = mlkem768.keygen()                         # post-quantum half
    x_sk, x_pk = x25519.keypair()                      # classical half
    hello = client_hello(host, ek + x_pk)              # 1184 + 32 = 1216 bytes
    with socket.create_connection((host, port), timeout=10) as s:
        s.sendall(b'\x16\x03\x01' + u16(len(hello)) + hello)
        head, msg = read_record(s)
        if head[0] == 0x15:
            return f'refused this hello (alert {msg[1]}), try a full TLS client'
        while len(msg) < 4 + int.from_bytes(msg[1:4], 'big'):
            msg += read_record(s)[1]
        server_hello = msg[:4 + int.from_bytes(msg[1:4], 'big')]
        retry, suite, group, key = parse_server_hello(server_hello)
        if retry:
            return f'classic only: server asked for {NAMES.get(group, hex(group))}'
        if group != HYBRID:
            return f'picked {NAMES.get(group, hex(group))}'
        ct, server_x = key[:1088], key[1088:]
        pq = mlkem768.decaps(dk, ct)                   # post-quantum secret
        classic = x25519.x25519(x_sk, server_x)        # classical secret
        shared = pq + classic                          # ML-KEM first, as in the spec
        k, iv = server_handshake_keys(shared, hello + server_hello)
        head, rec = read_record(s)
        while head[0] == 0x14:                         # skip ChangeCipherSpec
            head, rec = read_record(s)
        plain = aead.decrypt(k, iv, rec, head).rstrip(b'\x00')
        first = {8: 'EncryptedExtensions'}.get(plain[0], f'type {plain[0]}')
        return f'HYBRID PQ  key share {len(key)} bytes, decrypted {first} OK'


if __name__ == '__main__':
    for host in sys.argv[1:] or [os.environ.get('PQ_CHECK_HOST', 'cloudflare.com')]:
        t0 = time.perf_counter()
        try:
            result = check(host)
        except Exception as e:
            result = f'error: {e}'
        print(f'{host:<22} {result}  ({time.perf_counter() - t0:.1f}s)')
