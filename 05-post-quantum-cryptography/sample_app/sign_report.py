# Signs a monthly PDF report for auditors (example code, not run)
from cryptography.hazmat.primitives.asymmetric import ed25519

def sign(pdf_bytes, key: ed25519.Ed25519PrivateKey):
    return key.sign(pdf_bytes)
