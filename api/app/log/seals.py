"""Seals on maximum bids. A seal is public at once. Its salt stays encrypted until the close.

`web/lib/verify/seals.ts` computes the same seals. `tests/vectors/` keeps the two equal.
"""

import hashlib
import secrets

from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr

from app.log.errors import WrongSealKey


def new_salt() -> str:
    """32 random bytes in hex."""
    return secrets.token_hex(32)


def seal(maximum_cents: int, salt: str) -> str:
    return hashlib.sha256(f"{maximum_cents}:{salt}".encode()).hexdigest()


def encrypt_salt(salt: str, seal_key: SecretStr) -> str:
    """The salt as `bid_seals` stores it."""
    return Fernet(seal_key.get_secret_value()).encrypt(salt.encode()).decode()


def decrypt_salt(encrypted: str, seal_key: SecretStr) -> str:
    try:
        return Fernet(seal_key.get_secret_value()).decrypt(encrypted).decode()
    except InvalidToken as error:
        raise WrongSealKey from error
