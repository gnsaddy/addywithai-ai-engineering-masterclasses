"""hybrid_demo.py: why HYBRID key exchange is safe if EITHER half survives.

We make one session key from two secrets: X25519 (classical) + ML-KEM-768 (post-quantum).
Run: python hybrid_demo.py
"""
import hashlib, hmac, os
import mlkem768, x25519


def session_key(pq_secret, classic_secret):
    ikm = pq_secret + classic_secret        # same order as X25519MLKEM768
    return hmac.new(b'hybrid-demo', ikm, hashlib.sha256).digest()


# client side: one key pair for each half
ek, dk = mlkem768.keygen()
c_sk, c_pk = x25519.keypair()
# server side: answers both halves
pq_server, ct = mlkem768.encaps(ek)
s_sk, s_pk = x25519.keypair()
classic_server = x25519.x25519(s_sk, c_pk)
# client finishes both halves
pq_client = mlkem768.decaps(dk, ct)
classic_client = x25519.x25519(c_sk, s_pk)

k_client = session_key(pq_client, classic_client)
k_server = session_key(pq_server, classic_server)
print('client and server agree:', k_client == k_server)

# "Quantum attacker" breaks X25519 and learns the classical secret.
guess = session_key(os.urandom(32), classic_server)   # no ML-KEM secret
print('attacker who broke only X25519 gets the key:', guess == k_server)
# "Lattice attacker" breaks ML-KEM instead. Still missing the X25519 secret.
guess = session_key(pq_server, os.urandom(32))
print('attacker who broke only ML-KEM gets the key:', guess == k_server)
