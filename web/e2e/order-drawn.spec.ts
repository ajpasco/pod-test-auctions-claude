import { execFileSync } from "node:child_process";
import { type Browser, expect, type Page, test } from "@playwright/test";
import { formatTime } from "../lib/format.ts";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// The buyer's order as docs/mockup.html draws it after a failed payment (#b-declined, BUG-221),
// once Unpaid (#b-unpaid, BUG-255) and with its photo at 390 (#b-order, BUG-1). The sample Technics
// sale, lot 1254: Priya won it from Theo at $780. Locally, api/local/stripe.py stands in for
// Stripe's payment page.
const technics = "Technics SL-1200 MK2";
const shots = "../.pod/screenshots/STR-76";
// "before" while the old screens are captured, "after" otherwise.
const stage = process.env.SHOT_STAGE ?? "after";
const declinedCard = "4000 0000 0000 0002";
const didNotGoThrough = "The payment didn’t go through. Try again.";
const testMode =
  "Test mode: no real money moves. You’ll enter card details on the payment provider’s page, not here.";
const stopped =
  "Payments are stopped because the app's payment account changed. The team has been told." +
  " This order won't turn Unpaid while payments are stopped, and your time to pay moves on by" +
  " the length of the stop.";
/** The photo's size before BUG-1: 240 wide at most, at 4 by 3. */
const oldPhotoHeight = 180;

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

/** Sets the order's deadline, and gives it as the buyer reads it. */
function payBy(when: string) {
  const [time] = query(
    `UPDATE orders SET pay_by_at = date_trunc('minute', ${when})` +
      ` WHERE id = ${technicsOrder()} RETURNING to_json(pay_by_at)`,
  );
  return formatTime(time!, "America/New_York");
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
const payButton = (page: Page) =>
  main(page).getByRole("button", { name: "Pay $780" });
const photo = (page: Page) =>
  main(page).getByRole("img", { name: `Photo of ${technics}` });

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
      path: `${shots}/${stage}-${name}-${label}.png`,
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

/** Pays with a card the provider declines, and comes back to the order. */
async function declined(page: Page) {
  await payButton(page).click();
  await page.getByLabel("Card number").fill(declinedCard);
  await page.getByRole("button", { name: "Pay $780" }).click();
  await expect(page.getByText("Your card was declined.")).toBeVisible();
  await page.getByRole("link", { name: "Back to Lotline" }).click();
  await expect(page).toHaveURL(new RegExp(`/orders/${technicsOrder()}$`));
  await expect(main(page).getByRole("alert")).toBeVisible();
}

/** The order after a failed payment, as docs/mockup.html#b-declined draws it (BUG-221). */
async function expectDeclined(page: Page, deadline: string) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    const tag = main(page).getByText("Awaiting payment", { exact: true });
    await expect(tag).toBeVisible();
    await expect(
      main(page).getByRole("heading", { name: technics, level: 1 }),
    ).toBeVisible();
    await expect(
      main(page).getByText(`Final price $780 · pay by ${deadline}`, {
        exact: true,
      }),
    ).toBeVisible();
    await expect(main(page).getByRole("alert")).toHaveText(didNotGoThrough);
    await expect(payButton(page)).toBeVisible();
    // The header and photo stay (BUG-3).
    await expect(page.getByRole("banner")).toBeVisible();
    await expect(photo(page)).toBeVisible();
    // No seller line, no large figures, and no test-mode notice.
    await expect(main(page)).not.toContainText("Sold by");
    await expect(main(page).locator("dl")).toHaveCount(0);
    await expect(main(page).getByText("Pay by", { exact: true })).toHaveCount(0);
    await expect(main(page)).not.toContainText("Test mode");
    // In the mockup's order: tag, title, the line, the message, Pay.
    const tops = await Promise.all(
      [
        tag,
        main(page).getByRole("heading", { name: technics }),
        main(page).getByText(/^Final price \$780 · pay by/),
        main(page).getByRole("alert"),
        payButton(page),
      ].map(async (part) => (await part.boundingBox())!.y),
    );
    expect(tops).toEqual([...tops].sort((a, b) => a - b));
  }
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.evaluate(() => window.scrollTo(0, 0));
  await expect(payButton(page)).toBeInViewport({ ratio: 1 });
  await page.setViewportSize({ width: 1280, height: 900 });
}

test.beforeEach(() => {
  truncate("users, rate_limits, stripe_accounts CASCADE");
  loadSampleData();
});

test.afterEach(() => {
  truncate("stripe_accounts");
});

test("after a declined card the order shows one line, the message and Pay", async ({
  page,
  context,
  baseURL,
}) => {
  const deadline = payBy("now() + interval '1 day'");
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  await declined(page);
  await checkScreens(page, "declined");
  await expectDeclined(page, deadline);
});

test("choosing Pay and leaving without paying shows the same screen", async ({
  page,
  context,
  baseURL,
}) => {
  const deadline = payBy("now() + interval '1 day'");
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  await payButton(page).click();
  await expect(page.getByLabel("Card number")).toBeVisible();
  await page.getByRole("link", { name: "Back to Lotline" }).click();
  await expect(page).toHaveURL(new RegExp(`/orders/${technicsOrder()}$`));
  await expect(main(page).getByRole("alert")).toBeVisible();
  await checkScreens(page, "left");
  await expectDeclined(page, deadline);
});

test("an order awaiting payment with no failure keeps the seller, the figures and the notice", async ({
  page,
  context,
  baseURL,
}) => {
  const deadline = payBy("now() + interval '1 day'");
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  await checkScreens(page, "awaiting");
  const [day, hour] = deadline.split(", ");
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    await expect(main(page)).toContainText("Sold by Theo Lindqvist");
    await expect(
      main(page).getByText("Final price", { exact: true }),
    ).toBeVisible();
    await expect(main(page).getByText("$780", { exact: true })).toBeVisible();
    await expect(main(page).getByText("Pay by", { exact: true })).toBeVisible();
    await expect(main(page).getByText(day!, { exact: true })).toBeVisible();
    await expect(main(page).getByText(hour!, { exact: true })).toBeVisible();
    await expect(main(page)).toContainText(testMode);
    await expect(main(page).getByText(/· pay by/)).toHaveCount(0);
    await expect(main(page).getByRole("alert")).toHaveCount(0);
    await expect(payButton(page)).toBeVisible();
  }
});

test("at 390 the order's photo spans the content, as b-order draws it", async ({
  page,
  context,
  baseURL,
}) => {
  payBy("now() + interval '1 day'");
  await signIn(context, baseURL!, "priya@example.com");
  await page.setViewportSize({ width: 390, height: 700 });
  await openOrder(page);
  await page.evaluate(() => window.scrollTo(0, 0));
  const sizes = await photo(page).evaluate((image) => {
    const content = image.parentElement!;
    const style = getComputedStyle(content);
    return {
      width: image.getBoundingClientRect().width,
      height: image.getBoundingClientRect().height,
      content:
        content.clientWidth -
        parseFloat(style.paddingLeft) -
        parseFloat(style.paddingRight),
    };
  });
  expect(Math.abs(sizes.width - sizes.content)).toBeLessThanOrEqual(1);
  expect(sizes.width).toBeGreaterThan(300);
  // At 4 by 3, with no height cap.
  expect(Math.abs(sizes.height - (sizes.width * 3) / 4)).toBeLessThanOrEqual(1);
  // Pay stays in view at 390 by 700, unless the full-width photo alone pushes it out.
  const pay = (await payButton(page).boundingBox())!;
  const pushed = sizes.height - oldPhotoHeight;
  expect(pay.y + pay.height - pushed).toBeLessThanOrEqual(700);
});

test("at 1280 the order's photo is as before and Pay is in view", async ({
  page,
  context,
  baseURL,
}) => {
  payBy("now() + interval '1 day'");
  await signIn(context, baseURL!, "priya@example.com");
  await page.setViewportSize({ width: 1280, height: 720 });
  await openOrder(page);
  await page.evaluate(() => window.scrollTo(0, 0));
  const box = (await photo(page).boundingBox())!;
  expect(Math.round(box.width)).toBe(240);
  expect(Math.round(box.height)).toBe(oldPhotoHeight);
  await expect(payButton(page)).toBeInViewport({ ratio: 1 });
});

test("with payments stopped, BUG-256's message stays in place of Pay", async ({
  page,
  context,
  baseURL,
}) => {
  payBy("now() + interval '1 day'");
  query(
    "INSERT INTO stripe_accounts (id, account, stopped_at)" +
      " VALUES (1, 'acct_local_another-sandbox:test', now()) RETURNING id",
  );
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  await expect(main(page).getByRole("alert")).toHaveText(stopped);
  await expect(main(page).getByRole("button", { name: /Pay/ })).toHaveCount(0);
  await expect(main(page)).toContainText("Sold by Theo Lindqvist");
  await expect(main(page)).toContainText("Pay by");
});

test("the buyer's Unpaid order says the mockup's sentence, and the seller's is unchanged", async ({
  browser,
  baseURL,
}) => {
  const deadline = payBy("now() - interval '1 minute'");
  sweep();

  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await openOrder(buyer);
  await checkScreens(buyer, "unpaid");
  for (const width of [1280, 390]) {
    await buyer.setViewportSize({ width, height: 900 });
    await expect(main(buyer).getByText("Unpaid", { exact: true })).toBeVisible();
    await expect(
      main(buyer).getByRole("heading", { name: technics, level: 1 }),
    ).toBeVisible();
    await expect(main(buyer)).toContainText(
      `The 48 hours to pay ended on ${deadline}. This order can’t be paid now.` +
        " Admins can see how many orders an account left unpaid.",
    );
    await expect(main(buyer)).not.toContainText("admins can see it");
    await expect(main(buyer).getByRole("button", { name: /Pay/ })).toHaveCount(
      0,
    );
  }

  const seller = await pageFor(browser, baseURL!, "theo@example.com");
  await openOrder(seller);
  await expect(main(seller).getByText("Unpaid", { exact: true })).toBeVisible();
  await expect(main(seller)).toContainText(
    "Priya Raman didn’t pay within 48 hours. The order is closed, and you can list the item again.",
  );
  await expect(
    main(seller).getByRole("link", { name: "Sell an item" }),
  ).toHaveAttribute("href", "/sell");
  await expect(main(seller)).not.toContainText("Admins can see");
  await buyer.context().close();
  await seller.context().close();
});
