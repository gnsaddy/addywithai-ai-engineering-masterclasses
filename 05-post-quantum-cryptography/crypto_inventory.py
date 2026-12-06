"""crypto_inventory.py: step 1 of a post-quantum migration = find your quantum-weak crypto.

Scans a code folder for public-key crypto that a large quantum computer could break
(RSA, ECDSA, ECDH, DH, DSA, X25519, Ed25519), then applies Mosca's rule:
    if  data shelf life + migration time  >  years until a quantum threat,  act now.
Run: python crypto_inventory.py sample_app
"""
import os, re, sys

WEAK = {r'\bRSA\b|RS256|rsa_?\d{4}': 'RSA',
        r'\bX25519\b|x25519|\bECDH\b': 'X25519 / ECDH',
        r'ECDSA|ecdsa|secp256r1|P-256|prime256v1': 'ECDSA / P-256',
        r'Ed25519|ed25519': 'Ed25519',
        r'\bDSA\b|dhparam': 'DH / DSA'}
PQ = r'ML-KEM|MLKEM|mlkem|ML-DSA|SLH-DSA'
QUANTUM_YEARS = 10           # assumption to argue about, not a prediction
MIGRATION_YEARS = 3          # how long a real migration usually takes a team


def scan(root):
    hits, pq = [], 0
    for folder, _, files in os.walk(root):
        for name in files:
            path = os.path.join(folder, name)
            for n, line in enumerate(open(path, encoding='utf-8', errors='ignore'), 1):
                if re.search(PQ, line): pq += 1; continue
                for pattern, algo in WEAK.items():
                    if re.search(pattern, line):
                        hits.append((os.path.relpath(path, root), n, algo)); break
    return hits, pq


def shelf_life(root):
    for line in open(os.path.join(root, 'app.conf'), encoding='utf-8'):
        if line.startswith('data_retention_years'): return int(line.split('=')[1])
    return 1


if __name__ == '__main__':
    root = sys.argv[1] if len(sys.argv) > 1 else 'sample_app'
    hits, pq = scan(root)
    for path, n, algo in hits:
        print(f'{path + ":" + str(n):<18} {algo:<14} quantum-weak')
    life = shelf_life(root)
    total = life + MIGRATION_YEARS
    print(f'\nfound {len(hits)} quantum-weak uses, {pq} post-quantum uses')
    print(f'Mosca: shelf life {life} + migration {MIGRATION_YEARS} = {total} years vs threat in {QUANTUM_YEARS} years')
    print('verdict:', 'ACT NOW (harvest now, decrypt later risk)' if total > QUANTUM_YEARS else 'plan it, lower urgency')
