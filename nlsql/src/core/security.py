import base64
import hashlib

from cryptography.fernet import Fernet

from src.core.config import settings

_fernet_instance: Fernet | None = None


def _get_fernet() -> Fernet:
    """Derive a valid Fernet 32-byte key from the settings SECRET_KEY."""
    global _fernet_instance
    if _fernet_instance is None:
        key_hash = hashlib.sha256(settings.SECRET_KEY.encode()).digest()
        fernet_key = base64.urlsafe_b64encode(key_hash)
        _fernet_instance = Fernet(fernet_key)
    return _fernet_instance


def encrypt_password(password: str) -> str:
    """Symmetrically encrypt a plaintext password."""
    f = _get_fernet()
    return f.encrypt(password.encode()).decode()


def decrypt_password(encrypted_password: str) -> str:
    """Symmetrically decrypt an encrypted password back to plaintext."""
    f = _get_fernet()
    return f.decrypt(encrypted_password.encode()).decode()
