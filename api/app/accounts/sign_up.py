"""Joining by invite (REQ-1 AC1, AC2)."""

from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.accounts import email_confirmation, passwords, sessions
from app.accounts.errors import EmailTaken, InviteExpired, NameNotAllowed, NameTaken
from app.accounts.names import check_display_name
from app.db.models import Invite, User
from app.jobs import Job


async def check_invite(db: AsyncSession, token: str) -> None:
    """Raises InviteExpired unless the link can still be used."""
    if await db.scalar(_open_invite(token)) is None:
        raise InviteExpired


async def sign_up(
    db: AsyncSession, token: str, display_name: str, email: str, password: str
) -> tuple[str, Job]:
    """Uses the invite to make an account. Returns the token of its first session, and the job that
    emails the link to confirm its address."""
    # Before the password's slow hash, and before saying whether anyone has the name or email.
    await check_invite(db, token)
    await _refuse_taken(db, display_name, email)
    # This gives the connection back while the password is hashed.
    await db.commit()
    password_hash = await passwords.make_hash(password)

    # Anyone else with the same link waits here, then finds it used.
    invite = await db.scalar(_open_invite(token).with_for_update())
    if invite is None:
        raise InviteExpired
    user = User(email=email, display_name=display_name, password_hash=password_hash)
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:
        # Someone took the name or email a moment ago.
        await db.rollback()
        await _refuse_taken(db, display_name, email)
        raise
    invite.used_at = func.clock_timestamp()
    invite.new_user_id = user.id
    invite.email = None
    job = await email_confirmation.add_link(db, user.id)
    # This commits the account, the used invite, the email and the session together.
    return await sessions.start(db, user.id), job


async def refuse_beside(
    db: AsyncSession,
    token: object,
    display_name: object,
    email: object,
    wrong: dict[str, str],
) -> None:
    """For a form whose `wrong` fields have these messages. With a link that can still be used, a
    taken name or email raises NameTaken or EmailTaken naming every wrong field, so the form shows
    each message at once (REQ-1 AC2, BUG-34). Otherwise it does nothing, and the form is refused as
    before. Without such a link, nothing says who has an account."""
    if "token" in wrong or not isinstance(token, str):
        return
    if await db.scalar(_open_invite(token)) is None:
        return
    name = None
    if "display_name" not in wrong and isinstance(display_name, str):
        try:
            name = check_display_name(display_name)
        except NameNotAllowed:
            return
    address = email if "email" not in wrong and isinstance(email, str) else None
    await _refuse_taken(db, name, address, wrong)


def _open_invite(token: str) -> Select[Invite]:
    return select(Invite).where(
        Invite.token_hash == sessions.hash_token(token),
        Invite.used_at.is_(None),
        Invite.expires_at > func.clock_timestamp(),
    )


async def _refuse_taken(
    db: AsyncSession,
    display_name: str | None,
    email: str | None,
    wrong: dict[str, str] | None = None,
) -> None:
    """Raises NameTaken or EmailTaken, in any letter case. With both taken, it names both, and
    any other `wrong` fields with their messages. None is not looked for."""
    taken: list[NameTaken | EmailTaken] = []
    if display_name is not None and await db.scalar(
        select(User.id).where(func.lower(User.display_name) == func.lower(display_name))
    ):
        taken.append(NameTaken())
    if email is not None and await db.scalar(
        select(User.id).where(func.lower(User.email) == func.lower(email))
    ):
        taken.append(EmailTaken())
    if taken:
        fields = {name: text for each in taken for name, text in each.fields.items()}
        raise type(taken[0])(fields={**fields, **(wrong or {})})
