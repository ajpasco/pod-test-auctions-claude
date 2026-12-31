import { execFileSync } from "node:child_process";
import { expect, type Page, type Request, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// STR-86 (BUG-162): Verify result in the lost email opens that lot's verified result, the checks
// running at once (REQ-7 AC2, REQ-10 AC9; docs/mockup.html#m-lost). In the sample data Ines
// (Bidder 3) lost the Technics sale, lot 1254, to Priya.
const technics = "Technics SL-1200 MK2";
const INES = "ines.okafor@example.com";

test.use({ timezoneId: "America/New_York" });

/** The address the lost email's Verify result opens for lot 1254, as the app writes it. */
function lostEmailPath() {
  return execFileSync(
    "uv",
    [
      "run",
      "--quiet",
      "--directory",
      "../api",
      "python",
      "-c",
      `
import asyncio
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, Notification
from app.notify.messages import lost
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        auction = await db.scalar(
            select(Auction).join(Listing, Listing.id == Auction.listing_id).where(Listing.lot_number == 1254)
        )
        email = await lost.KIND.write(db, Notification(subject_id=auction.id))
        print(email.path)
    await engine.dispose()

asyncio.run(main())
`,
    ],
    { encoding: "utf8" },
  ).trim();
}

/** Holds the saved log back until `release`, so the checks can be seen running. */
async function holdLog(page: Page) {
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/api/auctions/*/log/file", async (route) => {
    await held;
    await route.continue();
  });
  return () => release();
}

async function expectVerified(page: Page) {
  const dialog = page.getByRole("dialog", { name: "Result verified" });
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText(`${technics} · Lot 1254`);
  await expect(dialog).toContainText(/Winner\s*Bidder 4/);
  await expect(dialog).toContainText(/Final price\s*\$780/);
  const checks = dialog
    .getByRole("list", { name: "Checks" })
    .getByRole("listitem");
  await expect(checks).toHaveCount(5);
  for (let place = 0; place < 5; place++)
    await expect(checks.nth(place)).toContainText("Pass");
  await expect(
    dialog
      .getByRole("list", { name: "Revealed maximums" })
      .getByRole("listitem"),
  ).toHaveCount(9);
  return dialog;
}

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
});

test("the lost email’s Verify result opens lot 1254 with its verified result running", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, INES);
  const path = lostEmailPath();
  expect(new URL(path, baseURL).pathname).toBe("/lots/1254");
  const release = await holdLog(page);
  await page.goto(path);
  // The checks start with nothing clicked.
  const checking = page.getByRole("dialog", { name: "Checking the result" });
  await expect(checking.getByRole("status")).toContainText(
    "Running the checks in your browser",
  );
  await expect(checking).toContainText(`${technics} · Lot 1254`);
  release();
  await expectVerified(page);
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await checkScreen(page);
    await page.screenshot({
      path: `../.pod/screenshots/STR-86/after-lost-email-${width}.png`,
      fullPage: true,
    });
  }
});

test("that address opened signed out gives the same result: checking needs no account", async ({
  page,
  baseURL,
}) => {
  const path = lostEmailPath();
  await page.goto(new URL(path, baseURL).toString());
  await expectVerified(page);
});

test("the closed lot’s own address opens the lot, with Verify result not yet opened", async ({
  page,
}) => {
  const asked: Request[] = [];
  let clicked = false;
  const early: Request[] = [];
  page.on("request", (request) => {
    if (!new URL(request.url()).pathname.endsWith("/log/file")) return;
    asked.push(request);
    if (!clicked) early.push(request);
  });
  await page.goto("/lots/1254");
  const lot = page.getByRole("dialog", { name: technics });
  const button = lot.getByRole("button", { name: "Verify result" });
  await expect(button).toBeVisible();
  await expect(
    page.getByRole("dialog", {
      name: /Checking the result|Result verified|Check failed/,
    }),
  ).toHaveCount(0);
  // Clicking needs the page to be running, so by then a result opened by the address would have
  // asked for the log: none did.
  clicked = true;
  await button.click();
  await expectVerified(page);
  expect(early).toEqual([]);
  expect(asked).toHaveLength(1);
});
