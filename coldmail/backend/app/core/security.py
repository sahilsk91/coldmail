from cryptography.fernet import Fernet
from .config import settings
import base64
import hashlib


def get_fernet() -> Fernet:
    """Get Fernet instance for encryption/decryption."""
    key = settings.encryption_key
    if not key:
        raise ValueError("ENCRYPTION_KEY not set in environment")
    
    # Ensure key is valid Fernet key (32 url-safe base64-encoded bytes)
    if len(key) != 44:
        # Derive a valid key from the provided secret
        key = base64.urlsafe_b64encode(
            hashlib.sha256(key.encode()).digest()
        ).decode()
    
    return Fernet(key.encode())


def encrypt_value(value: str) -> str:
    """Encrypt a string value."""
    if not value:
        return ""
    fernet = get_fernet()
    return fernet.encrypt(value.encode()).decode()


def decrypt_value(encrypted: str) -> str:
    """Decrypt an encrypted string value."""
    if not encrypted:
        return ""
    fernet = get_fernet()
    return fernet.decrypt(encrypted.encode()).decode()


def generate_encryption_key() -> str:
    """Generate a new Fernet-compatible encryption key."""
    return Fernet.generate_key().decode()
