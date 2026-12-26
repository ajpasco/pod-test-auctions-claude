import { execFileSync } from "node:child_process";
import { type Browser, expect, type Page, test } from "@playwright/test";
import { formatTime } from "../lib/format.ts";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// The sample Technics sale, lot 1254, which Priya won from Theo at $780, left unpaid past its
// 48 hours (REQ-8 AC4, AC9; docs/mockup.html#b-unpaid, #s-order-unpaid). No worker runs here, so
// each test closes the order as the minute sweep would.
const technics = "Technics SL-1200 MK2";
const shots = "../.pod/screenshots/STR-45";

test.use({ timezoneId: "America/New_York" });

/** Runs Python on the tests' own database, and gives what it prints. */
function python(code: string, ...args: string[]) {
  return execFileSync(
    "uv",
    ["run", "--quiet", "--directory", "../api", "python", "-c", code, ...args],
    { encoding: "utf8" },
  ).trim();
}

/** The first column of each row a query gives, as text. */
function query(statement: string) {
  return python(
    "import os, psycopg, sys\n" +
      'rows = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1]).fetchall()\n' +
      "print('\\n'.join(str(row[0]) for row in rows))",
    statement,
  )
    .split("\n")
    .filter(Boolean);
}

const technicsOrder = () =>
  query(
    "SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id" +
      " JOIN listings ON listings.id = listing_id WHERE lot_number = 1254",
  )[0]!;

/** Ends the order's 48 hours a minute ago, and gives its new deadline. */
function deadlinePassed() {
  const [payBy] = query(
    `UPDATE orders SET pay_by_at = date_trunc('minute', now()) - interval '1 minute'` +
      ` WHERE id = ${technicsOrder()} RETURNING to_json(pay_by_at)`,
  );
  return formatTime(payBy!, "America/New_York");
}

/** What the minute sweep does for an order past its deadline. */
function sweep() {
  python(
    `
import asyncio, sys
from app.db.engine import make_engine, make_sessions
from app.payments import deadline
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        await deadline.close(db, int(sys.argv[1]))
    await engine.dispose()

asyncio.run(main())
`,
    technicsOrder(),
  );
}

const main = (page: Page) => page.getByRole("main");

async function pageFor(browser: Browser, baseURL: string, email: string) {
  const context = await browser.newContext({
    baseURL,
    timezoneId: "America/New_York",
  });
  await signIn(context, baseURL, email);
  return context.newPage();
}

async function openOrder(page: Page) {
  await page.goto(`/orders/${technicsOrder()}`);
  await page.waitForLoadState("networkidle");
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

async function expectUnpaid(page: Page) {
  const tag = main(page).getByText("Unpaid", { exact: true });
  await expect(tag).toBeVisible();
  await expect(tag.locator("svg")).toHaveCount(0);
}

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
});

test("the sample order can be paid as loaded", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  await expect(main(page).getByText("Awaiting payment")).toBeVisible();
  await main(page).getByRole("button", { name: "Pay $780" }).click();
  await expect(page.getByLabel("Card number")).toBeVisible();
});

test("Pay after the deadline is refused and opens no payment page", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, "priya@example.com");
  deadlinePassed();
  await openOrder(page);
  await main(page).getByRole("button", { name: "Pay $780" }).click();
  await expect(main(page)).toContainText(
    "The 48 hours to pay have ended, so this order can't be paid now.",
  );
  expect(new URL(page.url()).pathname).toBe(`/orders/${technicsOrder()}`);
  expect(
    query(
      `SELECT stripe_session_id IS NULL FROM orders WHERE id = ${technicsOrder()}`,
    ),
  ).toEqual(["True"]);
});

test("after 48 hours the buyer and the seller see the order Unpaid, for good", async ({
  browser,
  baseURL,
}) => {
  const payBy = deadlinePassed();
  sweep();
  // A second sweep changes nothing.
  sweep();

  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await openOrder(buyer);
  await expectUnpaid(buyer);
  await expect(main(buyer)).toContainText(
    `The 48 hours to pay ended on ${payBy}. This order can’t be paid now. Admins can see how many orders an account left unpaid.`,
  );
  await expect(main(buyer).getByRole("button", { name: /Pay/ })).toHaveCount(0);
  await checkScreens(buyer, "buyer-unpaid");

  const seller = await pageFor(browser, baseURL!, "theo@example.com");
  await openOrder(seller);
  await expectUnpaid(seller);
  await expect(
    main(seller).getByRole("heading", { name: technics }),
  ).toBeVisible();
  await expect(main(seller)).toContainText(
    "Priya Raman didn’t pay within 48 hours. The order is closed, and you can list the item again.",
  );
  for (const gone of ["Final price", "Seller fee", "Owed to you", "$741"]) {
    await expect(main(seller)).not.toContainText(gone);
  }
  const sell = main(seller).getByRole("link", { name: "Sell an item" });
  await expect(sell).toHaveAttribute("href", "/sell");
  await checkScreens(seller, "seller-unpaid");
  await sell.click();
  await expect(seller).toHaveURL("/sell");

  expect(
    query(
      `SELECT count(*) FROM notifications WHERE kind = 'order_unpaid' AND subject_id = ${technicsOrder()}`,
    ),
  ).toEqual(["1"]);
  await buyer.context().close();
  await seller.context().close();
});
