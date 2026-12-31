import { execFileSync } from "node:child_process";
import { type Browser, expect, type Page, test } from "@playwright/test";
import { formatTime } from "../lib/format.ts";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// The sample Technics sale, lot 1254: Priya won it at $780 from Theo, who owes a $39 fee and is
// owed $741. Its order awaits payment, with a deadline 48 hours after the close.
const technics = "Technics SL-1200 MK2";
const shots = "../.pod/screenshots/STR-43";

test.use({ timezoneId: "America/New_York" });

/** Runs Python on the tests' own database, and gives what it prints. */
function python(code: string, ...args: string[]) {
  return execFileSync(
    "uv",
    ["run", "--quiet", "--directory", "../api", "python", "-c", code, ...args],
    {
      encoding: "utf8",
    },
  ).trim();
}

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  python(
    "import os, psycopg, sys\n" +
      'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])',
    statement,
  );
}

/** The Technics order's ID and deadline. */
function technicsOrder() {
  const [id, payBy] = python(
    "import os, psycopg\n" +
      'row = psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
      '"SELECT orders.id, orders.pay_by_at FROM orders JOIN auctions ON auctions.id = auction_id' +
      ' JOIN listings ON listings.id = listing_id WHERE lot_number = 1254").fetchone()\n' +
      "print(row[0], row[1].isoformat())",
  ).split(" ");
  return {
    address: `/orders/${id}`,
    payBy: formatTime(payBy, "America/New_York"),
  };
}

/** The page the button in this kind of email opens, for the Technics sale. */
function emailPath(kind: "won" | "sold") {
  return python(`
import asyncio
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, Notification
from app.notify.messages import KINDS
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        notification = await db.scalar(
            select(Notification)
            .join(Auction, Auction.id == Notification.subject_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Notification.kind == "${kind}", Listing.lot_number == 1254)
        )
        print((await KINDS["${kind}"].write(db, notification)).path)
    await engine.dispose()

asyncio.run(main())
`);
}

const main = (page: Page) => page.getByRole("main");

async function open(page: Page, address: string) {
  await page.goto(address);
  await page.waitForLoadState("networkidle");
}

async function pageFor(browser: Browser, baseURL: string, email: string) {
  const context = await browser.newContext({
    baseURL,
    timezoneId: "America/New_York",
  });
  await signIn(context, baseURL, email);
  return context.newPage();
}

/** Each width, in light and dark, with a screenshot of each width in light. */
async function checkScreens(page: Page, name: string) {
  for (const [width, label] of [
    [1280, "desktop"],
    [390, "phone"],
  ] as const) {
    await page.setViewportSize({ width, height: 900 });
    for (const colorScheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme });
      await checkScreen(page);
    }
    await page.emulateMedia({ colorScheme: "light" });
    await page.screenshot({
      path: `${shots}/after-${name}-${label}.png`,
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

/** The status, in words with an icon, so colour alone never shows it (REQ-14 AC7). */
async function expectStatus(page: Page, words: string) {
  const tag = main(page).getByText(words, { exact: true });
  await expect(tag).toBeVisible();
  await expect(tag.locator("svg")).toHaveCount(1);
}

/** Unpaid is the word alone, as b-unpaid and s-order-unpaid draw it (BUG-280, REQ-14 AC7). */
async function expectWordOnly(page: Page, words: string) {
  const tag = main(page).getByText(words, { exact: true });
  await expect(tag).toBeVisible();
  await expect(tag.locator("svg")).toHaveCount(0);
}

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
});

test("the buyer opens the order from the won lot, My bids and the won email, with no fee", async ({
  page,
  context,
  baseURL,
}) => {
  const { address, payBy } = technicsOrder();
  await signIn(context, baseURL!, "priya@example.com");

  await open(page, "/lots/1254");
  // The lot opens as a dialog over the auctions.
  const pay = page
    .getByRole("dialog", { name: technics })
    .getByRole("link", { name: "Pay $780" });
  await expect(pay).toHaveAttribute("href", address);
  await pay.click();
  await expect(page).toHaveURL(address);
  await page.waitForLoadState("networkidle");

  await expect(page).toHaveTitle(`${technics} · Order · Lotline`);
  await expect(
    main(page).getByRole("heading", { name: technics, level: 1 }),
  ).toBeVisible();
  await expectStatus(page, "Awaiting payment");
  await expect(main(page)).toContainText("Sold by Theo Lindqvist");
  await expect(
    main(page).getByText("Final price", { exact: true }),
  ).toBeVisible();
  await expect(main(page).getByText("$780", { exact: true })).toBeVisible();
  const [day, hour] = payBy.split(", ");
  await expect(main(page).getByText("Pay by", { exact: true })).toBeVisible();
  await expect(main(page).getByText(day!, { exact: true })).toBeVisible();
  await expect(main(page).getByText(hour!, { exact: true })).toBeVisible();
  await expect(main(page)).toContainText(
    "Test mode: no real money moves. You’ll enter card details on the payment provider’s page, not here.",
  );
  await expect(
    main(page).getByRole("img", { name: `Photo of ${technics}` }),
  ).toBeVisible();
  // Only the seller sees the fee and the amount owed (REQ-8 AC8).
  for (const hidden of ["fee", "Owed", "$39", "$741", "Bought by"]) {
    await expect(main(page)).not.toContainText(hidden);
  }
  await checkScreens(page, "buyer-awaiting");

  // The place for Pay stays in view on a laptop and a phone (BUG-1).
  for (const [width, height] of [
    [1280, 720],
    [390, 700],
  ] as const) {
    await page.setViewportSize({ width, height });
    await page.evaluate(() => window.scrollTo(0, 0));
    await expect(
      main(page).getByText(/^Test mode: no real money moves/),
    ).toBeInViewport({ ratio: 1 });
  }
  await page.setViewportSize({ width: 1280, height: 900 });

  // The price rows sit clear of the line above them (BUG-4).
  const gap = await main(page).evaluate((element) => {
    const above = [...element.querySelectorAll("p")].find((p) =>
      p.textContent?.startsWith("Sold by"),
    )!;
    const prices = element.querySelector("dl")!;
    return (
      prices.getBoundingClientRect().top - above.getBoundingClientRect().bottom
    );
  });
  expect(gap).toBeGreaterThanOrEqual(12);

  await open(page, "/my-bids");
  const row = main(page).getByRole("listitem").filter({ hasText: technics });
  await expect(row.getByText("Won", { exact: true })).toBeVisible();
  const fromMyBids = row.getByRole("link", { name: "Pay", exact: true });
  await expect(fromMyBids).toHaveAttribute("href", address);
  await fromMyBids.click();
  await expect(page).toHaveURL(address);
  await expect(
    main(page).getByRole("heading", { name: technics, level: 1 }),
  ).toBeVisible();

  expect(emailPath("won")).toBe(address);
  await open(page, emailPath("won"));
  await expect(
    main(page).getByRole("heading", { name: technics, level: 1 }),
  ).toBeVisible();
  await expectStatus(page, "Awaiting payment");
});

test("the seller opens the same order from My listings and the sold email, with the fee and amount owed", async ({
  page,
  context,
  baseURL,
}) => {
  const { address, payBy } = technicsOrder();
  await signIn(context, baseURL!, "theo@example.com");

  await open(page, "/my-listings");
  const row = main(page).getByRole("listitem").filter({ hasText: technics });
  const link = row.getByRole("link", { name: "Order", exact: true });
  await expect(link).toHaveAttribute("href", address);
  await link.click();
  await expect(page).toHaveURL(address);
  await page.waitForLoadState("networkidle");

  await expect(
    main(page).getByRole("heading", { name: technics, level: 1 }),
  ).toBeVisible();
  await expectStatus(page, "Awaiting payment");
  await expect(main(page)).toContainText(
    `Bought by Priya Raman, who has until ${payBy} to pay.`,
  );
  const terms = main(page).locator("dl");
  for (const [term, value] of [
    ["Final price", "$780"],
    ["Seller fee (5%)", "$39"],
    ["Owed to you", "$741"],
  ]) {
    await expect(
      terms
        .locator("div")
        .filter({ has: page.getByText(term, { exact: true }) }),
    ).toContainText(value);
  }
  await expect(main(page)).not.toContainText("Sold by");
  await checkScreens(page, "seller-awaiting");

  // The price rows sit clear of the line above them (BUG-4).
  const gap = await main(page).evaluate((element) => {
    const above = [...element.querySelectorAll("p")].find((p) =>
      p.textContent?.startsWith("Bought by"),
    )!;
    return (
      element.querySelector("dl")!.getBoundingClientRect().top -
      above.getBoundingClientRect().bottom
    );
  });
  expect(gap).toBeGreaterThanOrEqual(12);

  expect(emailPath("sold")).toBe(address);
  await open(page, emailPath("sold"));
  await expect(main(page)).toContainText("Owed to you");
});

test("a third account and an admin find no order, and a visitor is asked to sign in", async ({
  browser,
  page,
  baseURL,
}) => {
  const { address } = technicsOrder();
  // The sample admin is not part of the sample data.
  execFileSync("bin/sample-admin", { cwd: new URL("../../", import.meta.url).pathname });
  for (const email of ["garage@example.com", "admin@example.com"]) {
    const other = await pageFor(browser, baseURL!, email);
    const response = await other.goto(address);
    expect(response?.status(), email).toBe(404);
    await expect(main(other).getByRole("heading", { level: 1 })).toHaveText(
      "Order not found",
    );
    await expect(main(other)).not.toContainText(technics);
    await expect(main(other)).not.toContainText("$780");
    await other.context().close();
  }
  await open(page, address);
  await expect(page).toHaveURL(`/sign-in?next=${encodeURIComponent(address)}`);
});

test("each status has its words for the buyer and the seller", async ({
  browser,
  baseURL,
}) => {
  const { address, payBy } = technicsOrder();
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  const seller = await pageFor(browser, baseURL!, "theo@example.com");

  sql("UPDATE orders SET status = 'paid', paid_at = '2026-12-20T00:30Z'");
  await open(buyer, address);
  await expectStatus(buyer, "Paid");
  await expect(main(buyer)).toContainText(
    "You paid $780 on Dec 19, 7:30 PM EST.",
  );
  await expect(main(buyer)).not.toContainText("Pay by");
  await checkScreens(buyer, "buyer-paid");
  await open(seller, address);
  await expectStatus(seller, "Paid");
  await expect(main(seller)).toContainText("Bought by Priya Raman");
  await expect(main(seller)).toContainText("Owed to you");
  await expect(main(seller)).toContainText("Test mode: nothing is paid out.");
  await checkScreens(seller, "seller-paid");

  sql(`UPDATE orders SET status = 'unpaid', paid_at = NULL`);
  await open(buyer, address);
  await expectWordOnly(buyer, "Unpaid");
  await expect(main(buyer)).toContainText(
    `The 48 hours to pay ended on ${payBy}. This order can’t be paid now. Admins can see how many orders an account left unpaid.`,
  );
  await checkScreens(buyer, "buyer-unpaid");
  await open(seller, address);
  await expectWordOnly(seller, "Unpaid");
  await expect(main(seller)).toContainText(
    "Priya Raman didn’t pay within 48 hours. The order is closed, and you can list the item again.",
  );
  await expect(main(seller)).not.toContainText("Owed to you");
  await checkScreens(seller, "seller-unpaid");

  await buyer.context().close();
  await seller.context().close();
});

test("a suspended buyer can still open their order", async ({
  page,
  context,
  baseURL,
}) => {
  const { address } = technicsOrder();
  sql(
    "UPDATE users SET suspended_at = now() WHERE email = 'priya@example.com'",
  );
  await signIn(context, baseURL!, "priya@example.com");
  await open(page, address);
  await expect(
    main(page).getByRole("heading", { name: technics, level: 1 }),
  ).toBeVisible();
  await expectStatus(page, "Awaiting payment");
});
