"""Passwords, stored only as Argon2 hashes."""

import secrets

from anyio import CapacityLimiter, to_thread
from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()
# Checked when there is no hash, so that the answer takes as long either way.
_NO_HASH = _hasher.hash(secrets.token_urlsafe())
# Each hash or check takes 64 MB of memory, so only a few run at once and the rest wait.
_turns = CapacityLimiter(4)


def hash_password(password: str) -> str:
    """What is stored in place of a password. It is slow on purpose: async code calls
    `make_hash`."""
    return _hasher.hash(password)


async def make_hash(password: str) -> str:
    """`hash_password`, for async code."""
    return await to_thread.run_sync(hash_password, password, limiter=_turns)


async def matches(password: str, password_hash: str | None) -> bool:
    """Whether the password is the one that was hashed. Never true when there is no hash."""
    right = await to_thread.run_sync(
        _hasher.verify, password, password_hash or _NO_HASH, limiter=_turns
    )
    return right and password_hash is not None
