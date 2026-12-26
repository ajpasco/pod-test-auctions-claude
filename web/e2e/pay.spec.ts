import { execFileSync } from "node:child_process";
import { type Browser, expect, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// Paying for the sample Technics sale, lot 1254, which Priya won from Theo at $780. Locally,
// api/local/stripe.py stands in for Stripe's payment page (REQ-8, STR-44).
const technics = "Technics SL-1200 MK2";
const shots = "../.pod/screenshots/STR-44";
const goodCard = "4242 4242 4242 4242";
const declinedCard = "4000 0000 0000 0002";
const didNotGoThrough = "The payment didn’t go through. Try again.";
// Card data in stored text: "4242" with no letter or digit touching either side, or the full
// card number, so a timestamp's microseconds or a random id that holds 4242 doesn't count (BUG-300,
// the rule BUG-235 set).
const cardText = /(?<![A-Za-z0-9])4242(?![A-Za-z0-9])|4242424242424242/;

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

const main = (page: Page) => page.getByRole("main");

async function buyerPage(browser: Browser, baseURL: string) {
  const context = await browser.newContext({
    baseURL,
    timezoneId: "America/New_York",
  });
  await signIn(context, baseURL, "priya@example.com");
  return context.newPage();
}

async function openOrder(page: Page) {
  await page.goto(`/orders/${technicsOrder()}`);
  await page.waitForLoadState("networkidle");
}

/** The buyer chooses Pay and lands on the provider's page. */
async function choosePay(page: Page) {
  await main(page).getByRole("button", { name: "Pay $780" }).click();
  await expect(page.getByLabel("Card number")).toBeVisible();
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

/** The header and the item's photo stay on every look of the order (BUG-3). */
async function expectHeaderAndPhoto(page: Page) {
  await expect(page.getByRole("banner")).toBeVisible();
  await expect(
    main(page).getByRole("img", { name: `Photo of ${technics}` }),
  ).toBeVisible();
}

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
  // The sample sale closed three days before loading, so its 48 hours are over and nobody can
  // pay (REQ-8 AC9). Give the buyer a day left.
  query(
    "UPDATE orders SET pay_by_at = now() + interval '1 day' FROM auctions, listings" +
      " WHERE auctions.id = orders.auction_id AND listings.id = auctions.listing_id" +
      " AND lot_number = 1254 RETURNING orders.id",
  );
});

test("a good test card shows Confirming, then Paid, with one email to each side", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  await expect(main(page)).toContainText(
    "Test mode: no real money moves. You’ll enter card details on the payment provider’s page, not here.",
  );
  // Pay stays in view on a laptop (BUG-1).
  await page.setViewportSize({ width: 1280, height: 720 });
  await expect(
    main(page).getByRole("button", { name: "Pay $780" }),
  ).toBeInViewport({ ratio: 1 });
  // On a phone the photo spans the content (docs/mockup.html#b-order, STR-76), which the founder
  // accepted may push Pay below 390 by 700. Only that photo's extra height may push it out.
  await page.setViewportSize({ width: 390, height: 700 });
  await page.evaluate(() => window.scrollTo(0, 0));
  const photoHeight = (await main(page)
    .getByRole("img", { name: `Photo of ${technics}` })
    .boundingBox())!.height;
  const pay = (await main(page)
    .getByRole("button", { name: "Pay $780" })
    .boundingBox())!;
  expect(pay.y + pay.height - (photoHeight - 180)).toBeLessThanOrEqual(700);
  await checkScreens(page, "buyer-pay");

  await choosePay(page);
  // The card goes to the provider's page, never to the app's (REQ-8 AC5).
  expect(new URL(page.url()).port).toBe(process.env.LOCAL_PORT);

  // Back in the app, the result is asked for: hold the answer to see the wait.
  let release!: () => void;
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route("**/api/orders/*/payment/check", async (route) => {
    await held;
    await route.continue();
  });
  await page.getByLabel("Card number").fill(goodCard);
  await page.getByRole("button", { name: "Pay $780" }).click();
  await expect(page).toHaveURL(new RegExp(`/orders/${technicsOrder()}`));
  const confirming = main(page).getByRole("status").filter({
    hasText: "Confirming your payment",
  });
  await expect(confirming).toBeVisible();
  await expectHeaderAndPhoto(page);
  await expect(main(page)).toContainText("Final price $780");
  await expect(
    main(page).getByRole("button", { name: "Pay $780" }),
  ).toHaveCount(0);
  await checkScreens(page, "buyer-confirming");

  release();
  const paid = main(page).getByText("Paid", { exact: true });
  await expect(paid).toBeVisible();
  await expect(paid.locator("svg")).toHaveCount(1);
  await expect(main(page)).toContainText(/You paid \$780 on .+\./);
  await expect(main(page)).not.toContainText("Confirming your payment");
  // BUG-3 keeps the photo only while confirming and after a failure; the Paid order, as
  // docs/mockup.html#b-paid draws it, has the header and no photo (BUG-172).
  await expect(page.getByRole("banner")).toBeVisible();
  await expect(
    main(page).getByRole("img", { name: `Photo of ${technics}` }),
  ).toHaveCount(0);
  await checkScreens(page, "buyer-paid");

  // A reload keeps it Paid, and the address no longer asks again.
  await page.reload();
  await expect(main(page).getByText("Paid", { exact: true })).toBeVisible();

  // One payment email each, to the buyer and the seller.
  expect(
    query(
      "SELECT users.email FROM notifications JOIN users ON users.id = user_id" +
        ` WHERE kind = 'payment_received' AND subject_id = ${technicsOrder()} ORDER BY 1`,
    ),
  ).toEqual(["priya@example.com", "theo@example.com"]);
  // The database keeps only Stripe's reference.
  const kept = query(
    `SELECT row_to_json(orders)::text FROM orders WHERE id = ${technicsOrder()}`,
  )[0]!;
  expect(kept).toMatch(/"stripe_session_id":"cs_/);
  expect(kept).not.toMatch(cardText);
});

test("the card-data check catches card details but not chance digits", () => {
  for (const found of [
    '{"last4": "4242"}',
    "4242 4242 4242 4242",
    "4242424242424242",
  ]) {
    expect(found).toMatch(cardText);
  }
  expect('"paid_at":"2026-12-26T11:20:47.742429+00:00"').not.toMatch(cardText);
  expect('"paid_at":"2026-12-26T11:20:47.984242+00:00"').not.toMatch(cardText);
});

test("a declined card, and leaving the payment page, keep the order waiting with the message", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);

  await choosePay(page);
  await page.getByLabel("Card number").fill(declinedCard);
  await page.getByRole("button", { name: "Pay $780" }).click();
  await expect(page.getByText("Your card was declined.")).toBeVisible();
  await page.getByRole("link", { name: "Back to Lotline" }).click();

  await expect(page).toHaveURL(new RegExp(`/orders/${technicsOrder()}`));
  await expect(main(page).getByRole("alert")).toHaveText(didNotGoThrough);
  await expect(
    main(page).getByText("Awaiting payment", { exact: true }),
  ).toBeVisible();
  await expectHeaderAndPhoto(page);
  const again = main(page).getByRole("button", { name: "Pay $780" });
  await expect(again).toBeVisible();
  for (const [width, height] of [
    [1280, 720],
    [390, 700],
  ] as const) {
    await page.setViewportSize({ width, height });
    await expect(again).toBeInViewport({ ratio: 1 });
  }
  await checkScreens(page, "buyer-declined");

  // Choosing Pay again, then leaving without paying.
  await choosePay(page);
  await page.getByRole("link", { name: "Back to Lotline" }).click();
  await expect(main(page).getByRole("alert")).toHaveText(didNotGoThrough);
  await expect(
    main(page).getByText("Awaiting payment", { exact: true }),
  ).toBeVisible();
  expect(
    query(`SELECT status FROM orders WHERE id = ${technicsOrder()}`),
  ).toEqual(["awaiting_payment"]);
});

test("Pay in two tabs opens the same Stripe page", async ({
  browser,
  baseURL,
}) => {
  const first = await buyerPage(browser, baseURL!);
  const second = await first.context().newPage();
  await openOrder(first);
  await openOrder(second);
  await choosePay(first);
  await choosePay(second);
  expect(second.url()).toBe(first.url());
  await first.context().close();
});

test("when Stripe can't be reached, the shared message shows and the order still waits", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  // The API's answer when the provider is down.
  await page.route("**/api/orders/*/payment", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({
        code: "payments_unavailable",
        message: "That didn't go through. Try again.",
      }),
    }),
  );
  await main(page).getByRole("button", { name: "Pay $780" }).click();
  await expect(main(page).getByRole("alert")).toHaveText(
    "That didn't go through. Try again.",
  );
  await expect(
    main(page).getByText("Awaiting payment", { exact: true }),
  ).toBeVisible();
  await expect(
    main(page).getByRole("button", { name: "Pay $780" }),
  ).toBeVisible();
  await expectHeaderAndPhoto(page);
});

test("a suspended buyer can pay", async ({ page, context, baseURL }) => {
  query(
    "UPDATE users SET suspended_at = now() WHERE email = 'priya@example.com' RETURNING id",
  );
  await signIn(context, baseURL!, "priya@example.com");
  await openOrder(page);
  await choosePay(page);
  await page.getByLabel("Card number").fill(goodCard);
  await page.getByRole("button", { name: "Pay $780" }).click();
  await expect(main(page).getByText("Paid", { exact: true })).toBeVisible();
});

test("the seller sees no Pay", async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL });
  await signIn(context, baseURL!, "theo@example.com");
  const page = await context.newPage();
  await openOrder(page);
  await expect(main(page)).toContainText("Owed to you");
  await expect(main(page).getByRole("button", { name: /^Pay/ })).toHaveCount(0);
  await context.close();
});
