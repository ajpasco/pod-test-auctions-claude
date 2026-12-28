"""What the load proofs share: k6 in a container on the proof setup's network, the machine it all
runs on, the plans the k6 scripts in load/ follow, and the measures their answers are held to."""

import bisect
import json
import math
import os
import platform
import secrets
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlencode

from sqlalchemy import text

# The API's own modules, when this runs from anywhere but api/ (as pytest does).
sys.path.append(str(Path(__file__).parents[2] / "api"))

from app.auctions.increments import increment
from app.seed import load_test

if TYPE_CHECKING:
    from stage import Proof, Stack

ROOT = Path(__file__).parents[2]
# Pinned, so a published result names the k6 that made it.
K6_IMAGE = "grafana/k6:1.4.2"
# The setup as k6 reaches it from inside the Compose network: through the load balancer, as the
# browsers do, with the Origin of the app's own pages.
INSIDE = {
    "api": "http://balancer:8001",
    "ws": "ws://balancer:8001/ws",
    "web": "http://balancer:8000",
    "web_host": os.environ.get("APP_HOST", ""),
    "origin": f"http://{os.environ.get('APP_HOST', '')}",
}


def expected(name: str) -> dict[str, Any]:
    """The proof's targets, from proof/load/expected.json."""
    found: dict[str, Any] = json.loads(
        (Path(__file__).parent / "expected.json").read_text("utf-8")
    )[name]
    return found


# The machine


def _out(*command: str) -> str:
    try:
        done = subprocess.run(
            command, capture_output=True, text=True, check=False, timeout=120
        )
    except OSError, subprocess.TimeoutExpired:
        return ""
    return done.stdout.strip()


def machine() -> str:
    """The computer the setup and k6 run on, and the share Docker gives the containers."""
    if platform.system() == "Darwin":
        cpu = _out("sysctl", "-n", "machdep.cpu.brand_string")
        memory = int(_out("sysctl", "-n", "hw.memsize") or 0)
        system = f"macOS {platform.mac_ver()[0]}"
    else:
        info = Path("/proc/cpuinfo")
        names = [
            line.split(":", 1)[1].strip()
            for line in (info.read_text().splitlines() if info.exists() else [])
            if line.startswith("model name")
        ]
        cpu = names[0] if names else platform.processor()
        memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        system = f"{platform.system()} {platform.release()}"
    docker = _out(
        "docker",
        "info",
        "--format",
        "{{.NCPU}}|{{.MemTotal}}|{{.ServerVersion}}|{{.OperatingSystem}}",
    ).split("|")
    k6_version = _out("docker", "run", "--rm", K6_IMAGE, "version") or "unknown"
    lines = [
        (
            f"Machine: {cpu or 'unknown processor'}, {os.cpu_count()} CPUs,"
            f" {memory / 2**30:.0f} GB memory, {system} ({platform.machine()})."
        ),
    ]
    if len(docker) == 4:
        lines.append(
            f"Docker {docker[2]} on {docker[3]}: {docker[0]} CPUs and"
            f" {int(docker[1]) / 2**30:.1f} GB memory for every container."
        )
    lines.append(
        f"k6: {k6_version}, from {K6_IMAGE}, in a container on the setup's network. The setup"
        " and k6 share this one machine."
    )
    return "\n".join(lines)


# k6


@dataclass
class K6Run:
    exit_code: int
    # k6's own summary.
    output: str
    # What the script logged, one JSON object a line.
    lines: list[dict[str, Any]]


def k6(script: str, config: dict[str, Any], minutes: int) -> K6Run:
    """Runs load/<script> with k6 on the proof setup's network. Each list in `config` goes to its
    own file, which the script shares between its users; the rest is /work/config.json."""
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        small = {k: v for k, v in config.items() if not isinstance(v, list)}
        small["run"] = secrets.token_hex(4)
        (work / "config.json").write_text(json.dumps(small), "utf-8")
        for key, value in config.items():
            if isinstance(value, list):
                (work / f"{key}.json").write_text(json.dumps(value), "utf-8")
        command = [
            "docker",
            "run",
            "--rm",
            "--network",
            f"{os.environ['PROOF_PROJECT']}_default",
            "--ulimit",
            "nofile=65536:65536",
            "--volume",
            f"{ROOT / 'load'}:/load:ro",
            "--volume",
            f"{work}:/work",
            K6_IMAGE,
            "run",
            "--no-color",
            "--quiet",
            "--log-format",
            "raw",
            "--log-output",
            "file=/work/lines.jsonl",
            f"/load/{script}",
        ]
        try:
            done = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
                timeout=minutes * 60,
            )
            exit_code, output = done.returncode, (done.stdout + done.stderr)
        except subprocess.TimeoutExpired as stopped:
            exit_code, output = -1, f"k6 was stopped after {minutes} minutes. {stopped}"
        found = work / "lines.jsonl"
        lines = []
        for line in found.read_text("utf-8").splitlines() if found.exists() else []:
            try:
                lines.append(json.loads(line))
            except ValueError:
                output += f"\n{line}"
    return K6Run(exit_code, _summary(output), lines)


def _summary(output: str) -> str:
    """The end of k6's summary, without blank lines."""
    return "\n".join(
        [line.rstrip() for line in output.splitlines() if line.strip()][-60:]
    )


# Plans


def rising_maximums(count: int, first_cents: int) -> list[int]:
    """Maximums that each top the one before by its increment, so that in order each is the
    lowest bid allowed next, and a bid overtaken in flight is refused."""
    maximums = [first_cents]
    while len(maximums) < count:
        maximums.append(maximums[-1] + increment(maximums[-1]))
    return maximums


def search_queries() -> list[dict[str, Any]]:
    """Searches of the seeded catalog: words, lot numbers, and words with filters. `finds` is
    `some` for a search that must find lots, `lot` for a lot number that must find its lot, and
    `any` for one that may find none."""

    def query(finds: str, lot: int | None = None, **asked: object) -> dict[str, Any]:
        return {"path": "/api/lots?" + urlencode(asked), "finds": finds, "lot": lot}

    words = (
        "camera",
        "watch",
        "chair",
        "lamp",
        "bicycle",
        "piano",
        "guitar",
        "typewriter",
        "painting",
        "leica",
        "omega",
        "teak",
        "walnut",
        "serviced",
        "bracelet",
        "restored",
        "leica camera",
        "dive watch",
        "steel bicycle",
        "brass desk lamp",
        "Portland",
        "Chicago",
        "Santa Fe",
        "Music",
        "Cameras",
    )
    found = [query("some", search=word) for word in words]
    # Live ones: a tenth of the seeded lots is scheduled and a tenth closed.
    for n in (2, 12_347, 50_005, 99_998):
        number = load_test.FIRST_NUMBER + n
        found.append(query("lot", number, search=str(number)))
    found += [
        query("some", search="camera", category="Cameras"),
        query(
            "some",
            search="watch",
            lowest_price_cents=10_000,
            highest_price_cents=500_000,
        ),
        query("some", search="lamp", sort="most_bids"),
        query("some", search="guitar", sort="newest"),
        query("some", search="bicycle", sort="highest_price"),
        query("some", search="chair", sort="lowest_price"),
        query("some", search="camera", page=2),
        query("some", search="camera", show="closed"),
        query("some", search="watch", show="scheduled"),
        query("any", search="piano", show="ending_soon"),
        query("some", category="Music"),
        query("some", sort="newest"),
        query("any", search="zeppelin"),
    ]
    return found


def main_pages(lot: int, seller: int, cookie: str) -> list[dict[str, Any]]:
    """The main pages: a visitor's, and a signed-in bidder's with their cookie."""
    visitor = (
        ("Browse", "/"),
        ("Search", "/?q=camera"),
        ("Category", "/?category=Watches&sort=most_bids"),
        ("Closed lots", "/?show=closed"),
        ("A lot with bids", f"/lots/{lot}"),
        ("A seller's profile", f"/profiles/{seller}"),
        ("Verify", "/verify"),
        ("Sign in", "/sign-in"),
    )
    signed_in = (
        ("My bids", "/my-bids"),
        ("Watchlist", "/watchlist"),
        ("My listings", "/my-listings"),
        ("Settings", "/settings"),
        ("Sell", "/sell"),
    )
    return [{"name": name, "path": path, "cookie": None} for name, path in visitor] + [
        {"name": name, "path": path, "cookie": cookie} for name, path in signed_in
    ]


async def seed_listings(stack: Stack) -> int:
    """The 100,000 listings of `python -m app.seed --load-test`, added once. The listings now."""
    async with stack.sessions() as db:
        await load_test.load(db)
        return int(await db.scalar(text("SELECT count(*) FROM listings")) or 0)


# Measures


def percentile(values: list[float], share: float) -> float | None:
    """The nearest-rank percentile: the smallest value at least `share` of them are within."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def stats(values: list[float], unit: str = "answers") -> str:
    if not values:
        return "none"
    return (
        f"{len(values)} {unit}, median {percentile(values, 0.5):.0f} ms,"
        f" 95% within {percentile(values, 0.95):.0f} ms, slowest {max(values):.0f} ms"
    )


def within(proof: Proof, what: str, values: list[float], target_ms: int) -> bool:
    """Checks that 95% of `values` are within the target. A miss names the times."""
    p95 = percentile(values, 0.95)
    line = stats(values)
    met = p95 is not None and p95 <= target_ms
    if met:
        proof.note(f"{what}: {line}.")
    return proof.check(
        f"95% of {what} within {target_ms} ms",
        "met",
        "met" if met else f"missed: {line}",
    )


def update_delays(
    bids: list[tuple[int, int]], messages: list[tuple[int, int]], since: int
) -> list[float]:
    """For each accepted bid at or after `since`, given as (time, bid count after it), how long
    until a message holding it, a count at least as high, reached the watcher. Endless if none
    did. Messages are (time received, bid count), in the order they came."""
    times = [t for t, _ in messages]
    highest: list[int] = []
    for _, count in messages:
        highest.append(max(count, highest[-1]) if highest else count)
    delays: list[float] = []
    for at, count in bids:
        if at < since:
            continue
        found = bisect.bisect_left(highest, count)
        delays.append(times[found] - at if found < len(times) else math.inf)
    return delays
