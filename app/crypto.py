"""Symmetric encryption for sensitive channel config (SMTP passwords, webhook
URLs). Uses Fernet with a key derived from the app's JWT secret, so no extra
key management is needed. NOT for password hashing — see app/security.py.

Note: rotating GROWTREE_JWT_SECRET invalidates previously encrypted values;
users would need to re-enter channel credentials. Acceptable for this app.
"""
import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


def _fernet() -> Fernet:
    # Derive a stable 32-byte key from the secret; urlsafe-b64 as Fernet expects.
    digest = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt(plaintext: str) -> str:
    """Encrypt a UTF-8 string, returning a token safe to store in a text column."""
    if plaintext is None:
        return None
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str | None:
    """Decrypt a token produced by encrypt(). Returns None if it can't be
    decrypted (e.g. secret rotated or value corrupted)."""
    if not token:
        return None
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return None
