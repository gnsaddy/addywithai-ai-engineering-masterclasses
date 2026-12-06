"""kem_demo.py: ML-KEM-768 in 3 steps. Alice and Bob agree on a secret key.

Run: python kem_demo.py
"""
import time
import mlkem768

t0 = time.perf_counter()
ek, dk = mlkem768.keygen()           # 1. Bob: key pair, sends ek (public)
t1 = time.perf_counter()
alice_key, ct = mlkem768.encaps(ek)  # 2. Alice: new secret + ciphertext for Bob
t2 = time.perf_counter()
bob_key = mlkem768.decaps(dk, ct)    # 3. Bob opens it with dk (private)
t3 = time.perf_counter()

print(f'public key (ek): {len(ek)} bytes   private key (dk): {len(dk)} bytes')
print(f'ciphertext:      {len(ct)} bytes   shared secret:    {len(bob_key)} bytes')
print(f'Alice key: {alice_key.hex()[:24]}...')
print(f'Bob key:   {bob_key.hex()[:24]}...')
print('same key:', alice_key == bob_key)
ms = [round(1000 * x) for x in (t1 - t0, t2 - t1, t3 - t2)]
print(f'time (pure Python): keygen {ms[0]} ms, encaps {ms[1]} ms, decaps {ms[2]} ms')

tampered = bytearray(ct); tampered[100] ^= 1   # an attacker flips one bit
same = mlkem768.decaps(dk, bytes(tampered)) == alice_key
print('tampered ciphertext gives same key:', same)
