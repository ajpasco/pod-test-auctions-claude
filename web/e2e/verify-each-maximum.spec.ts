import { execFileSync } from "node:child_process";
import { expect, type Locator, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData } from "./support/session.ts";

// STR-86 (BUG-194): a Sold result lists each revealed maximum and whether it matches its seal,
// newest first, under the five checks (REQ-10 AC9; docs/mockup.html#v-result). The sample data's
// Technics sale (lot 1254) has nine bids: Bidder 4's $790 wins over Bidder 3's $770.
const technics = "Technics SL-1200 MK2";
const root = new URL("../../", import.meta.url).pathname;

// Bid, bidder and maximum in dollars, newest first, as api/app/seed/closed.py places them.
const TECHNICS_BIDS = [
  [9, 4, 790],
  [8, 3, 770],
  [7, 1, 700],
  [6, 4, 650],
  [5, 2, 600],
  [4, 3, 550],
  [3, 1, 500],
  [2, 2, 450],
  [1, 1, 400],
] as const;

test.use({ timezoneId: "America/New_York" });

function python(code: string) {
  execFileSync("uv", [
    "run",
    "--quiet",
    "--directory",
    "../api",
    "python",
    "-c",
    code,
  ]);
}

async function open(page: Page, lot: number, title = technics) {
  await page.goto(`/lots/${lot}`);
  const dialog = page.getByRole("dialog", { name: title });
  await dialog.getByRole("button", { name: "Verify result" }).click();
  const result = page.getByRole("dialog", {
    name: /Result verified|Check failed/,
  });
  await expect(result).toBeVisible();
  return result;
}

const checks = (dialog: Locator) =>
  dialog.getByRole("list", { name: "Checks" });
const maximums = (dialog: Locator) =>
  dialog.getByRole("list", { name: "Revealed maximums" });

async function shoot(page: Page, name: string) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await checkScreen(page);
    await page.screenshot({
      path: `../.pod/screenshots/STR-86/${name}-${width}.png`,
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
});

test("Verify result on Sold lot 1254 lists nine revealed maximums, newest first, under the five checks", async ({
  page,
}) => {
  const dialog = await open(page, 1254);
  await expect(dialog).toHaveAccessibleName("Result verified");
  await expect(checks(dialog).getByRole("listitem")).toHaveCount(5);
  await expect(checks(dialog)).toContainText(
    "All 9 maximums match their seals",
  );
  await expect(
    dialog.getByRole("heading", { name: "Revealed maximums" }),
  ).toBeVisible();
  const rows = maximums(dialog).getByRole("listitem");
  await expect(rows).toHaveCount(9);
  for (const [place, [bid, bidder, dollars]] of TECHNICS_BIDS.entries()) {
    await expect(rows.nth(place)).toHaveText(
      `Bid ${bid} · Bidder ${bidder}$${dollars}Matches its seal`,
    );
  }
  // Under the checks, as v-result draws it.
  const listed = (await checks(dialog).boundingBox())!;
  const revealed = (await maximums(dialog).boundingBox())!;
  expect(revealed.y).toBeGreaterThan(listed.y + listed.height - 1);
  // The rest of the result stays.
  await expect(dialog).toContainText(/Winner\s*Bidder 4/);
  await expect(dialog).toContainText(/Final price\s*\$780/);
  await expect(dialog).toContainText(/Winning maximum\s*\$790/);
  await expect(dialog).toContainText(/Runner-up’s maximum\s*\$770/);
  await expect(dialog).toContainText(/Increment\s*\$10/);
  await expect(dialog).toContainText("Final fingerprint");
  await shoot(page, "after-sold");
});

test('a Sold log with bid 6’s seal changed shows "No match" on bid 6 and fails the seals check', async ({
  page,
}) => {
  execFileSync("bin/tamper", ["1254", "maximum", "6", "460"], { cwd: root });
  const dialog = await open(page, 1254);
  await expect(dialog).toHaveAccessibleName("Check failed");
  const seals = checks(dialog)
    .getByRole("listitem")
    .filter({ hasText: /maximums? match(es)? (their|its) seals?/i });
  await expect(seals).toContainText("Fail");
  const rows = maximums(dialog).getByRole("listitem");
  await expect(rows).toHaveCount(9);
  for (const [place, [bid]] of TECHNICS_BIDS.entries()) {
    const row = rows.nth(place);
    await expect(row).toContainText(`Bid ${bid} · `);
    if (bid === 6) {
      await expect(row).toContainText("$460");
      await expect(row).toContainText("No match");
      await expect(row).not.toContainText("Matches its seal");
    } else {
      await expect(row).toContainText("Matches its seal");
      await expect(row).not.toContainText("No match");
    }
  }
  await shoot(page, "after-tampered");
});

test("a Sold lot with one bid has one row under Revealed maximums", async ({
  page,
}) => {
  // A closed log with exactly one bid, $420 over a $250 start, written as the shared logs are
  // (tests/vectors/auctions/make.py). The shared one-bidder log has two bids: its bidder raised.
  const log = JSON.parse(
    execFileSync(
      "uv",
      [
        "run",
        "--quiet",
        "--directory",
        "../api",
        "python",
        "-c",
        `
import json, sys
sys.path.insert(0, "../tests/vectors/auctions")
import make
bids = [(1, 420_00, make.END - 4 * make.HOUR)]
print(json.dumps(make.auction("single", 250_00, bids, lot=1256, title="Olivetti Lettera 22")))
`,
      ],
      { encoding: "utf8" },
    ),
  );
  // The Technics lot made to agree with that log: its number, price and winner.
  python(`
import asyncio
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Bid, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        listing = await db.scalar(select(Listing).where(Listing.lot_number == 1254))
        auction = await db.scalar(select(Auction).where(Auction.listing_id == listing.id))
        listing.lot_number = ${Number(log.lot)}
        auction.current_price_cents = ${Number(log.price)}
        auction.leading_bid_id = await db.scalar(
            select(Bid.id).where(Bid.auction_id == auction.id, Bid.bidder_number == ${Number(log.winner)})
            .order_by(Bid.sequence.desc()).limit(1)
        )
    await engine.dispose()

asyncio.run(main())
`);
  await page.route("**/api/auctions/*/log/file", (route) =>
    route.fulfill({ json: log }),
  );
  const dialog = await open(page, Number(log.lot));
  await expect(dialog).toHaveAccessibleName("Result verified");
  const rows = maximums(dialog).getByRole("listitem");
  await expect(rows).toHaveCount(1);
  await expect(rows.first()).toHaveText("Bid 1 · Bidder 1$420Matches its seal");
});

test("a cancelled auction shows no revealed maximums: they stay sealed", async ({
  page,
}) => {
  // Lot 1291 cancelled as an admin's removal would.
  python(`
import asyncio
from sqlalchemy import select
from app.auctions.clock import db_now, in_ms
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.log import entries
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        auction = await db.scalar(
            select(Auction).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == 1291).with_for_update()
        )
        auction.status = "cancelled"
        await db.flush()
        now = await db_now(db)
        await entries.add(db, auction.id, "cancelled", {"time": in_ms(now), "reason": "Not as described."})
    await engine.dispose()

asyncio.run(main())
`);
  // Asked for its result as the lost email asks: the lot still opens, with nothing revealed.
  await page.goto("/lots/1291?verify");
  const lot = page.getByRole("dialog").first();
  // Its own log has loaded, its bids still sealed: the page has read what it shows.
  const entries = lot
    .getByRole("list", { name: "Bid log" })
    .getByRole("listitem");
  await expect(entries.filter({ hasText: /Bid \d+/ }).first()).toContainText(
    "Sealed",
  );
  await expect(
    page.getByRole("heading", { name: "Revealed maximums" }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("list", { name: "Revealed maximums" }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("dialog", { name: /Result verified|Check failed/ }),
  ).toHaveCount(0);
  const auction = (await (await page.request.get("/api/lots/1291")).json())
    .auction_id;
  const file = await (
    await page.request.get(`/api/auctions/${auction}/log/file`)
  ).text();
  expect(file).not.toMatch(/maximum|salt/i);
});
