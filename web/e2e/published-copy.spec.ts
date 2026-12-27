import { execFileSync } from "node:child_process";
import { expect, type Locator, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData } from "./support/session.ts";

// The public copy of a closed lot's log (REQ-10 AC7, STR-37). The tests publish to the stand-in for
// GitHub that Playwright starts with `python -m local`. Each lot is published once a run, because
// the stand-in keeps its files and never overwrites one.
const technics = "Technics SL-1200 MK2";
const lamp = "Paper table lamp, 1970s";
const SAME =
  "The public copy’s final fingerprint must be the same. If it differs, this log was changed after it was published.";

test.use({ timezoneId: "America/New_York" });

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
});

/** Runs the publishing task for a sample lot, as the worker does once it closes. */
function publish(lot: number) {
  execFileSync("uv", [
    "run",
    "--quiet",
    "--directory",
    "../api",
    "python",
    "-c",
    `
import asyncio, sys
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.log import publishing
from app.settings import get_settings

async def main(lot):
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        auction_id = await db.scalar(
            select(Auction.id).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == lot)
        )
        await publishing.publish(db, auction_id)
    await engine.dispose()

asyncio.run(main(int(sys.argv[1])))
`,
    String(lot),
  ]);
}

async function verify(page: Page, lot: number, title: string) {
  await page.goto(`/lots/${lot}`);
  await page.waitForLoadState("networkidle");
  await page
    .getByRole("dialog", { name: title })
    .getByRole("button", { name: "Verify result" })
    .click();
  const dialog = page.getByRole("dialog", { name: "Result verified" });
  await expect(dialog).toBeVisible();
  return dialog;
}

/** The final fingerprint of the log the page checked, from the saved log. */
async function finalFingerprint(page: Page, lot: number): Promise<string> {
  const found = await page.request.get(`/api/lots/${lot}`);
  const { auction_id } = await found.json();
  const file = await (
    await page.request.get(`/api/auctions/${auction_id}/log/file`)
  ).json();
  return file.entries.at(-1).hash;
}

async function checkScreens(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    for (const colorScheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme });
      await checkScreen(page);
    }
  }
  await page.emulateMedia({ colorScheme: "light" });
  await page.setViewportSize({ width: 1280, height: 900 });
}

async function expectPublished(page: Page, dialog: Locator, lot: number) {
  const final = await finalFingerprint(page, lot);
  await expect(dialog).toContainText(
    new RegExp(`Final fingerprint\\s*${final}`),
  );
  await expect(dialog).toContainText(SAME);
  await expect(dialog).not.toContainText("Not published yet.");
  const link = dialog.getByRole("link", {
    name: "Compare with the public copy",
  });
  await expect(link).toBeVisible();

  // The link opens the copy, and its final fingerprint is the one shown.
  const href = await link.getAttribute("href");
  expect(href).toMatch(new RegExp(`/lots/${lot}\\.json$`));
  const copy = await (await page.request.get(href!)).json();
  expect(copy.lot).toBe(lot);
  expect(copy.entries.at(-1).hash).toBe(final);
  return copy;
}

test("until it is published, the result says so and links nowhere", async ({
  page,
}) => {
  const dialog = await verify(page, 1254, technics);
  await expect(dialog).toContainText(/Final fingerprint\s*Not published yet\./);
  await expect(
    dialog.getByRole("link", { name: "Compare with the public copy" }),
  ).toHaveCount(0);
  await expect(dialog).not.toContainText(SAME);
});

test("once published, the final fingerprint sits beside Compare with the public copy", async ({
  page,
}) => {
  publish(1254);
  const dialog = await verify(page, 1254, technics);
  const copy = await expectPublished(page, dialog, 1254);
  // The copy is the saved log: the result and every bid's receipt code.
  expect([copy.status, copy.winner, copy.price, copy.start]).toEqual([
    "sold",
    4,
    780_00,
    400_00,
  ]);
  const bids = copy.entries.filter(
    (entry: { kind: string }) => entry.kind === "bid",
  );
  expect(bids).toHaveLength(9);
  for (const bid of bids)
    expect(bid.code).toBe(`${bid.data.bid}-${bid.hash.slice(0, 12)}`);
  await checkScreens(page);
});

test("an unsold lot is published too", async ({ page }) => {
  publish(1249);
  const dialog = await verify(page, 1249, lamp);
  await expect(dialog).toContainText("No bids, so there is no winner or price.");
  const copy = await expectPublished(page, dialog, 1249);
  expect([copy.status, copy.winner, copy.price]).toEqual([
    "unsold",
    null,
    null,
  ]);
  await checkScreens(page);
});
