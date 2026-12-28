"""Backup restore (REQ-17 AC9, REQ-16 AC7, D-19 c).

The setup holds an auction of every kind: sold, unsold, live, scheduled and cancelled, and one live
lot that ends after the restore. A day passes for the worker's backup, so its minute sweep takes
the nightly backup, as on a host. Then the environment is lost, database, bucket and all, and a
fresh one is made from that backup alone, following docs/deploy.md's "Restore" word for word: the
commands of its steps are read from that file and run as written, with only the placeholders
filled in.

Expected: the newest backup is at most 24 hours old; both migration branches show a revision; the
restored SEAL_KEY opens every sealed maximum; the app starts and bin/live-check passes; every
auction is there with its status, and its saved log passes the separate verifier, the chains of
live, scheduled and cancelled lots and the results of closed ones; and the live lot closes in the
restored environment, with a result that verifies.

PROOF_RESTORE_FAULT breaks the run on purpose, for proof/operations/test_run.py: `old-backup`
moves every backup's record 25 hours back before the newest is chosen, and `wrong-seal-key` starts the
restored environment with a SEAL_KEY of its own.
"""

import asyncio
import os
import re
import tempfile
from datetime import timedelta
from pathlib import Path
from typing import Any

from _ops import ROOT, Clock, compose, expected, script
from cryptography.fernet import Fernet
from pydantic import SecretStr
from sqlalchemy import make_url, text
from stage import Account, Proof, Stack, proof

from app.auctions import scheduling
from app.auctions.clock import db_now
from app.db.engine import make_engine, make_sessions
from app.db.models import LOT_NUMBERS, Listing, ListingPhoto
from app.log import seals
from app.log.errors import WrongSealKey
from app.settings import StorageSettings, load
from app.storage import fetch_file

RESTORED = "lotline_restored"
# Inside the database's container, where the restore's commands run.
INSIDE = {
    "<server address>": "postgresql://lotline:lotline@127.0.0.1:5432/postgres",
    f"<address of {RESTORED}>": f"postgresql://lotline:lotline@127.0.0.1:5432/{RESTORED}",
    "<file>": "/tmp/backup.dump",  # noqa: S108 - in the container, which holds nothing else
}
APP = ("api1", "api2", "worker", "web1", "web2")


def restore_section() -> str:
    """docs/deploy.md's "Restore", up to the next heading of its level."""
    text_ = (ROOT / "docs" / "deploy.md").read_text("utf-8")
    found = re.search(r"^## Restore\n(.*?)(?=^## )", text_, re.MULTILINE | re.DOTALL)
    if not found:
        raise RuntimeError('docs/deploy.md has no "## Restore" section')
    return found[1]


def step(section: str, number: int) -> str:
    """One numbered step of the section, with its indented lines."""
    found = re.search(
        rf"^{number}\. (.*?)(?=^\d+\. |^\S|\Z)", section, re.MULTILINE | re.DOTALL
    )
    if not found:
        raise RuntimeError(f'docs/deploy.md\'s "Restore" has no step {number}')
    return found[1]


def commands(text_: str) -> list[str]:
    """The lines of the step's fenced blocks, with the placeholders filled in."""
    lines = [
        line.strip()
        for block in re.findall(r"```\n(.*?)```", text_, re.DOTALL)
        for line in block.splitlines()
        if line.strip()
    ]
    filled = []
    for line in lines:
        for placeholder, value in INSIDE.items():
            line = line.replace(placeholder, value)
        if re.search(r"<[^>]+>", line):
            raise RuntimeError(f"A placeholder the proof cannot fill: {line}")
        filled.append(line)
    return filled


def inline(text_: str, holding: str) -> str:
    """The step's one inline command that holds `holding`."""
    found = [c for c in re.findall(r"`([^`]+)`", text_) if holding in c]
    if len(found) != 1:
        raise RuntimeError(f"Expected one command with {holding!r}, found {found}")
    return found[0]


async def scheduled_lot(stack: Stack, seller: Account, title: str) -> int:
    """A one-day auction that opens tomorrow, as a seller who sets a start makes it. Its ID."""
    async with stack.sessions() as db:
        now = await db_now(db)
        listing = Listing(
            seller_id=seller.user_id,
            lot_number=await db.scalar(LOT_NUMBERS.next_value()),
            title=title,
            description="Made by the proof tests in proof/.",
            category="Other",
            location="Portland, OR",
            starting_price_cents=100_00,
            length_days=1,
            starts_at=now + timedelta(days=1),
            status="published",
            published_at=now,
        )
        db.add(listing)
        await db.flush()
        db.add(
            ListingPhoto(
                listing_id=listing.id,
                position=1,
                upload_key=f"uploads/proof-{listing.id}",
                small_key=f"proof/{listing.id}/small.webp",
                medium_key=f"proof/{listing.id}/medium.webp",
                large_key=f"proof/{listing.id}/large.webp",
                checked_at=now,
            )
        )
        auction = await scheduling.schedule(db, listing)
        await db.commit()
        return auction.id


async def statuses(stack: Stack) -> dict[int, tuple[str, int]]:
    """Each auction's status and the number of its log entries."""
    async with stack.sessions() as db:
        rows = await db.execute(
            text(
                "SELECT a.id, a.status, count(e.sequence) FROM auctions a"
                " LEFT JOIN log_entries e ON e.auction_id = a.id GROUP BY a.id ORDER BY a.id"
            )
        )
        return {row[0]: (row[1], row[2]) for row in rows}


async def wait_for_backup(stack: Stack, after: int, longest: float) -> dict[str, Any]:
    """The worker's first backup row past `after` once it has a result."""
    deadline = asyncio.get_running_loop().time() + longest
    while True:
        async with stack.sessions() as db:
            row = (
                await db.execute(
                    text(
                        "SELECT id, result, stored_file FROM ops_runs WHERE kind = 'backup'"
                        " AND id > :after AND result IS NOT NULL ORDER BY id DESC LIMIT 1"
                    ),
                    {"after": after},
                )
            ).first()
        if row or asyncio.get_running_loop().time() > deadline:
            return dict(row._mapping) if row else {}
        await asyncio.sleep(2)


async def restore(proof: Proof, stack: Stack) -> None:
    want = expected("restore")
    fault = os.environ.get("PROOF_RESTORE_FAULT", "")
    clock = Clock()

    # An auction of every kind
    seller = await stack.account("Restore Seller")
    first = await stack.account("Restore Bidder One")
    second = await stack.account("Restore Bidder Two")
    # Over 2 minutes away, so the bids do not move the end.
    sold = await stack.lot(seller, "Restore sold lot", timedelta(seconds=130))
    unsold = await stack.lot(seller, "Restore unsold lot", timedelta(seconds=25))
    live = await stack.lot(seller, "Restore live lot", timedelta(hours=2))
    later = await stack.lot(seller, "Restore closes later", timedelta(minutes=9))
    await scheduled_lot(stack, seller, "Restore scheduled lot")
    cancelled = await stack.lot(seller, "Restore cancelled lot", timedelta(hours=2))
    for lot in (sold, live, later):
        for who, cents in ((first, 150_00), (second, 210_00)):
            answer = await stack.bid(who, lot.auction_id, cents)
            proof.check(
                f"{who.name}'s bid on {lot.title}",
                201,
                answer.status_code if answer else None,
            )
    async with stack.sessions() as db:
        listing = await db.scalar(
            text("SELECT listing_id FROM auctions WHERE id = :id"),
            {"id": cancelled.auction_id},
        )
    answer = await stack.http.post(
        f"{stack.api}/api/listings/{listing}/cancel", headers=seller.headers
    )
    proof.check("the seller cancels a lot", 204, answer.status_code)
    for lot, closed in ((sold, "sold"), (unsold, "unsold")):
        status = await stack.wait_closed(lot.auction_id, timedelta(seconds=180))
        proof.check(f"{lot.title} closes before the backup", closed, status)
    before = await statuses(stack)
    proof.note(
        f"{clock():.1f}s: auctions before the backup: "
        + ", ".join(f"{i} {s} ({n} entries)" for i, (s, n) in before.items())
    )

    # The nightly backup: a day passes, and the worker's sweep takes the next one.
    async with stack.sessions() as db:
        last = int(
            await db.scalar(text("SELECT coalesce(max(id), 0) FROM ops_runs")) or 0
        )
        await db.execute(
            text(
                "UPDATE ops_runs SET started_at = started_at - interval '1 day',"
                " finished_at = finished_at - interval '1 day' WHERE kind = 'backup'"
            )
        )
        await db.commit()
    backup = await wait_for_backup(stack, last, want["backup_wait_seconds"])
    proof.check("the worker takes the nightly backup", "passed", backup.get("result"))
    if backup.get("result") != "passed":
        return
    proof.note(f"{clock():.1f}s: the worker stored {backup['stored_file']}.")
    section = restore_section()

    # 1. Stop the front end, the API and the worker.
    compose("stop", "--timeout", "10", *APP)
    proof.note(f"{clock():.1f}s: step 1, the app stopped.")

    # 2. The newest backup that passed, as ops_runs names it.
    if fault == "old-backup":
        async with stack.sessions() as db:
            await db.execute(
                text(
                    "UPDATE ops_runs SET started_at = started_at - interval '25 hours',"
                    " finished_at = finished_at - interval '25 hours' WHERE kind = 'backup'"
                )
            )
            await db.commit()
        proof.note(
            "PROOF_RESTORE_FAULT=old-backup: every backup's record is 25 hours older."
        )
    async with stack.sessions() as db:
        newest = (
            await db.execute(
                text(
                    "SELECT stored_file, extract(epoch FROM now() - started_at) / 3600 AS hours"
                    " FROM ops_runs WHERE kind = 'backup' AND result = 'passed'"
                    " AND stored_file IS NOT NULL ORDER BY started_at DESC, id DESC LIMIT 1"
                )
            )
        ).one()
    hours = float(newest.hours)
    proof.note(
        f"Step 2: the newest backup is {newest.stored_file}, {hours:.2f} hours old."
    )
    if not proof.check(
        f"the newest backup is at most {want['newest_backup_hours']} hours old",
        True,
        hours <= want["newest_backup_hours"],
    ):
        proof.note(
            f"The backup is too old: {newest.stored_file} is {hours:.2f} hours old, over"
            f" {want['newest_backup_hours']}. The restore stops here."
        )
        return
    folder = Path(tempfile.mkdtemp())
    dump = folder / "backup.dump"
    await asyncio.to_thread(fetch_file, load(StorageSettings), newest.stored_file, dump)
    proof.note(
        f"{clock():.1f}s: step 2, downloaded {newest.stored_file},"
        f" {dump.stat().st_size} bytes."
    )

    # The environment is lost: its database and its bucket. A fresh one has only the file.
    compose("down", "--volumes", "--remove-orphans")
    compose("up", "--detach", "--wait", "--no-deps", "db", "local")
    proof.note(f"{clock():.1f}s: a fresh environment: an empty database server.")

    # 3. An empty database, and the restore into it, as written.
    compose("cp", str(dump), "db:/tmp/backup.dump")
    for command in commands(step(section, 3)):
        started = clock()
        done = compose("exec", "-T", "db", "sh", "-c", command, check=False)
        proof.note(
            f"{started:.1f}s: step 3, `{command}`: exit {done.returncode} in"
            f" {clock() - started:.1f}s {(done.stdout + done.stderr).strip()[:500]}"
        )
        proof.check(f"step 3: {command.split()[0]} exits 0", 0, done.returncode)

    # 4. DATABASE_URL names the new database; both branches show a revision.
    current = inline(step(section, 4), "alembic current")
    done = compose(
        "run",
        "--rm",
        "--no-deps",
        "--workdir",
        "/lotline",
        "--env",
        f"DATABASE_URL=postgresql://lotline:lotline@db:5432/{RESTORED}",
        "migrate",
        "sh",
        "-c",
        current,
        check=False,
    )
    said = (done.stdout + done.stderr).strip()
    proof.note(f"{clock():.1f}s: step 4, `{current}`:\n{said}")
    revisions = re.findall(r"^(\w+) \(head\)", said, re.MULTILINE)
    proof.check("step 4: both branches show a revision", want["heads"], len(revisions))

    url = make_url(os.environ["DATABASE_URL"]).set(database=RESTORED)
    engine = make_engine(url.render_as_string(hide_password=False))
    restored = Stack(make_sessions(engine))
    try:
        seal_key = os.environ["SEAL_KEY"]
        if fault == "wrong-seal-key":
            seal_key = Fernet.generate_key().decode()
            proof.note(
                "PROOF_RESTORE_FAULT=wrong-seal-key: the restored SEAL_KEY differs."
            )
        if not await seal_key_opens(proof, restored, seal_key):
            return

        # 5. Start the API, the worker and the front end, then run bin/live-check.
        compose(
            "up",
            "--detach",
            "--wait",
            "--no-deps",
            *APP,
            "balancer",
            env={"PROOF_DATABASE": RESTORED, "SEAL_KEY": seal_key},
        )
        proof.note(f"{clock():.1f}s: step 5, the app started on {RESTORED}.")
        code, said = await asyncio.to_thread(script, "bin/live-check")
        proof.note(f"{clock():.1f}s: step 5, bin/live-check ({code}):\n{said}")
        proof.check("step 5: bin/live-check passes", 0, code)

        await every_log_verifies(proof, restored, before, want)

        # The live lot closes in the restored environment.
        status = await restored.wait_closed(
            later.auction_id,
            later.ends_at - await restored.now() + timedelta(seconds=90),
        )
        proof.check(f"{later.title} closes after the restore", "sold", status)
        code, said = restored.verify(await restored.log_file(later.auction_id))
        proof.note(f"The separate verifier on {later.title}:\n{said}")
        proof.check(f"{later.title}: the separate verifier's exit code", 0, code)
        proof.note(f"{clock():.1f}s: done.")
    finally:
        await restored.http.aclose()
        await engine.dispose()


async def seal_key_opens(proof: Proof, stack: Stack, seal_key: str) -> bool:
    """Whether the restored SEAL_KEY opens every sealed maximum the backup holds. Without the key
    they were sealed with, no live auction can close."""
    async with stack.sessions() as db:
        sealed = list(
            await db.scalars(
                text("SELECT encrypted_salt FROM bid_seals WHERE revealed_at IS NULL")
            )
        )
    opened = 0
    for each in sealed:
        try:
            seals.decrypt_salt(each, SecretStr(seal_key))
            opened += 1
        except WrongSealKey:
            pass
    proof.note(
        f"The restored SEAL_KEY opens {opened} of {len(sealed)} sealed maximums."
    )
    if proof.check(
        "SEAL_KEY opens every sealed maximum of the backup",
        True,
        bool(sealed) and opened == len(sealed),
    ):
        return True
    proof.note(
        "SEAL_KEY is wrong: it is not the key the backup's sealed maximums were made with, so no"
        " live auction could close. Set SEAL_KEY to the lost environment's. The restore stops"
        " here."
    )
    return False


async def every_log_verifies(
    proof: Proof,
    stack: Stack,
    before: dict[int, tuple[str, int]],
    want: dict[str, Any],
) -> None:
    """Every auction of the backup is restored with its status and entries, and its saved log,
    read through the restored API, passes the separate verifier."""
    after = await statuses(stack)
    proof.check(
        "every auction is restored with its status and log entries", before, after
    )
    kinds: dict[str, int] = {}
    for auction_id, (status, _) in after.items():
        kinds[status] = kinds.get(status, 0) + 1
        log = await stack.log_file(auction_id)
        code, said = stack.verify(log)
        proof.note(
            f"Auction {auction_id} ({status}): {said.splitlines()[0] if said else ''}"
        )
        proof.check(
            f"auction {auction_id} ({status}): its saved log says {status}",
            status,
            log["status"],
        )
        proof.check(
            f"auction {auction_id} ({status}): the separate verifier's exit code",
            want["verifier_exit"],
            code,
        )
    proof.check("auctions restored of each kind", want["kinds"], kinds)


if __name__ == "__main__":
    proof("restore", restore)
