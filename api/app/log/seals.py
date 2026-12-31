"""Seals on maximum bids. A seal is public at once. Its salt stays encrypted until the close.

`web/lib/verify/seals.ts` computes the same seals. `tests/vectors/` keeps the two equal.
"""

import hashlib
import secrets

from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db.models import Auction, Bid, BidSeal
from app.log.errors import WrongSealKey

WRONG_KEY = (
    "SEAL_KEY cannot open the seals of the live auctions, so they could not close. Put back"
    " the key the backup was made with: see Restore in docs/deploy.md."
)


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


async def refuse_wrong_key(
    sessions: async_sessionmaker[AsyncSession], seal_key: SecretStr
) -> None:
    """Stops the API or the worker at its start when `seal_key` cannot open every seal of a live
    auction, so no bid is sealed under a second key and each can still close (REQ-16 AC7, REQ-4
    AC4, BUG-382). With no such seal any valid key starts."""
    async with sessions() as db:
        sealed = await db.scalars(
            select(BidSeal.encrypted_salt)
            .join(Bid, Bid.id == BidSeal.bid_id)
            .join(Auction, Auction.id == Bid.auction_id)
            .where(Auction.status == "live", BidSeal.revealed_at.is_(None))
        )
        for encrypted in sealed:
            try:
                decrypt_salt(encrypted, seal_key)
            except WrongSealKey:
                raise SystemExit(WRONG_KEY) from None
