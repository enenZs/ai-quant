"""API Key 加密存储（Fernet）。"""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet


def _fernet_from_secret(secret: str) -> Fernet:
    key = hashlib.sha256(secret.encode()).digest()
    fkey = base64.urlsafe_b64encode(key)
    return Fernet(fkey)


def encrypt_text(plain: str, secret: str) -> str:
    f = _fernet_from_secret(secret)
    return f.encrypt(plain.encode()).decode()


def decrypt_text(token: str, secret: str) -> str:
    f = _fernet_from_secret(secret)
    return f.decrypt(token.encode()).decode()
