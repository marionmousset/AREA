import base64
import hashlib
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import Settings

_PREFIX = "v1:"


def encrypt_token(token: str, settings: Settings) -> str:
    key = hashlib.sha256(settings.secret_key.get_secret_value().encode()).digest()
    nonce = secrets.token_bytes(12)
    encrypted = AESGCM(key).encrypt(nonce, token.encode(), None)
    value = base64.urlsafe_b64encode(nonce + encrypted).decode()
    return f"{_PREFIX}{value}"


def decrypt_token(token: str, settings: Settings) -> str:
    if not token.startswith(_PREFIX):
        return token

    key = hashlib.sha256(settings.secret_key.get_secret_value().encode()).digest()
    encrypted = base64.urlsafe_b64decode(token[len(_PREFIX) :])
    nonce, ciphertext = encrypted[:12], encrypted[12:]
    return AESGCM(key).decrypt(nonce, ciphertext, None).decode()
