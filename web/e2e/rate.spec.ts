import { execFileSync } from "node:child_process";
import { type Browser, expect, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// The sample Technics sale, lot 1254: Priya won it at $780 from Theo. Each test marks its order
// Paid, which the buyer can then rate once (REQ-9 AC1, AC3; docs/mockup.html#b-paid, #b-rated).
const technics = "Technics SL-1200 MK2";
const shots = "../.pod/screenshots/STR-47";

test.use({ timezoneId: "America/New_York" });

/** Runs Python on the tests' own database, and gives what it prints. */
function python(code: string, ...args: string[]) {
  return execFileSync(
    "uv",
    ["run", "--quiet", "--directory", "../api", "python", "-c", code, ...args],
    { encoding: "utf8" },
  ).trim();
}

/** Runs a query on the tests' own database, and gives the first value of its first row. */
function sql(statement: string) {
  return python(
    "import os, psycopg, sys\n" +
      'row = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])' +
      ".fetchone() if sys.argv[1].lstrip().upper().startswith('SELECT') else None\n" +
      "print(row[0] if row else '')",
    statement,
  );
}

const technicsOrderId = () =>
  sql(
    "SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id" +
      " JOIN listings ON listings.id = listing_id WHERE lot_number = 1254",
  );
const ratingCount = () => Number(sql("SELECT count(*) FROM ratings"));
const theoProfile = () =>
  `/profiles/${sql("SELECT id FROM users WHERE email = 'theo@example.com'")}`;

function setStatus(status: "paid" | "unpaid" | "awaiting_payment") {
  const paidAt = status === "paid" ? "'2026-12-20T00:30Z'" : "NULL";
  sql(`UPDATE orders SET status = '${status}', paid_at = ${paidAt}`);
}

const main = (page: Page) => page.getByRole("main");
const post = (page: Page) =>
  main(page).getByRole("button", { name: "Post rating" });
const comment = (page: Page) =>
  main(page).getByRole("textbox", { name: "Comment (optional)" });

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

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
});

test("the buyer posts 5 stars with a comment, and the order and Theo's profile show it", async ({
  browser,
  baseURL,
}) => {
  setStatus("paid");
  const address = `/orders/${technicsOrderId()}`;
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await open(buyer, address);

  // The form, as docs/mockup.html#b-paid draws it, with no photo (BUG-172).
  await expect(
    main(buyer).getByRole("heading", { name: technics }),
  ).toBeVisible();
  await expect(main(buyer).getByRole("img")).toHaveCount(0);
  const form = main(buyer).getByRole("group", { name: "Rate Theo Lindqvist" });
  await expect(form).toBeVisible();
  for (const name of ["1 star", "2 stars", "3 stars", "4 stars", "5 stars"]) {
    await expect(form.getByRole("radio", { name, exact: true })).toBeVisible();
  }
  // Stars, not numbered boxes (BUG-5).
  await expect(form).not.toContainText(/[1-5]/);
  await expect(form.locator("svg")).toHaveCount(5);
  await expect(main(buyer)).toContainText(
    "Up to 500 characters. Ratings are public and can’t be changed.",
  );
  await checkScreens(buyer, "buyer-paid");

  await form.getByRole("radio", { name: "5 stars" }).check();
  await comment(buyer).fill("Well packed, and it runs at perfect speed.");
  await post(buyer).click();

  const said = main(buyer).getByRole("status");
  await expect(said).toHaveText("You rated Theo Lindqvist 5 stars.");
  await expect(form).toHaveCount(0);
  await expect(post(buyer)).toHaveCount(0);
  await checkScreens(buyer, "buyer-rated");

  // It stays after a reload, with no form.
  await open(buyer, address);
  await expect(main(buyer)).toContainText("You rated Theo Lindqvist 5 stars.");
  await expect(post(buyer)).toHaveCount(0);
  expect(ratingCount()).toBe(1);

  await open(buyer, theoProfile());
  await expect(main(buyer)).toContainText("5.0 · 1 rating");
  await expect(main(buyer)).toContainText(
    "Well packed, and it runs at perfect speed.",
  );
  await buyer.context().close();
});

test("the seller's paid order has no rating form", async ({
  browser,
  baseURL,
}) => {
  setStatus("paid");
  const seller = await pageFor(browser, baseURL!, "theo@example.com");
  await open(seller, `/orders/${technicsOrderId()}`);
  await expect(main(seller)).toContainText("Bought by Priya Raman");
  await expect(main(seller).getByRole("group")).toHaveCount(0);
  await expect(post(seller)).toHaveCount(0);
  await expect(main(seller)).not.toContainText("Rate ");
  await checkScreens(seller, "seller-paid");
  await seller.context().close();
});

test("with no stars it asks for them and keeps the comment", async ({
  browser,
  baseURL,
}) => {
  setStatus("paid");
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await open(buyer, `/orders/${technicsOrderId()}`);
  await comment(buyer).fill("Well packed.");
  await post(buyer).click();
  const form = main(buyer).getByRole("group", { name: "Rate Theo Lindqvist" });
  await expect(form).toHaveAccessibleDescription("Choose 1 to 5 stars.");
  await expect(main(buyer)).toContainText("Choose 1 to 5 stars.");
  await expect(comment(buyer)).toHaveValue("Well packed.");
  expect(ratingCount()).toBe(0);
  await checkScreens(buyer, "buyer-rate-error");

  // Choosing stars takes the message away, and the rating goes through.
  await form.getByRole("radio", { name: "1 star", exact: true }).check();
  await post(buyer).click();
  await expect(main(buyer).getByRole("status")).toHaveText(
    "You rated Theo Lindqvist 1 star.",
  );
  await buyer.context().close();
});

test("a comment of 501 characters is refused, and one of 500 is taken", async ({
  browser,
  baseURL,
}) => {
  setStatus("paid");
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await open(buyer, `/orders/${technicsOrderId()}`);
  await main(buyer).getByRole("radio", { name: "4 stars" }).check();
  await comment(buyer).fill("a".repeat(501));
  await post(buyer).click();
  await expect(comment(buyer)).toHaveAccessibleDescription(
    /Keep the comment to 500 characters\./,
  );
  await expect(comment(buyer)).toHaveValue("a".repeat(501));
  expect(ratingCount()).toBe(0);

  await comment(buyer).fill("a".repeat(500));
  await post(buyer).click();
  await expect(main(buyer).getByRole("status")).toHaveText(
    "You rated Theo Lindqvist 4 stars.",
  );
  expect(ratingCount()).toBe(1);
  await buyer.context().close();
});

test("a double click posts one rating", async ({ browser, baseURL }) => {
  setStatus("paid");
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await open(buyer, `/orders/${technicsOrderId()}`);
  await main(buyer).getByRole("radio", { name: "5 stars" }).check();
  await post(buyer).dblclick();
  await expect(main(buyer).getByRole("status")).toHaveText(
    "You rated Theo Lindqvist 5 stars.",
  );
  await expect(main(buyer).getByRole("alert")).toHaveCount(0);
  expect(ratingCount()).toBe(1);
  await buyer.context().close();
});

test("an order awaiting payment or Unpaid has no rating form, and the Unpaid one no photo", async ({
  browser,
  baseURL,
}) => {
  const address = `/orders/${technicsOrderId()}`;
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await open(buyer, address);
  await expect(main(buyer)).toContainText("Awaiting payment");
  await expect(post(buyer)).toHaveCount(0);

  setStatus("unpaid");
  await open(buyer, address);
  await expect(main(buyer)).toContainText("The 48 hours to pay ended on");
  await expect(post(buyer)).toHaveCount(0);
  // docs/mockup.html#b-unpaid draws no photo (BUG-172).
  await expect(main(buyer).getByRole("img")).toHaveCount(0);
  await checkScreens(buyer, "buyer-unpaid");
  await buyer.context().close();
});

test("a suspended buyer is told so, and nothing is posted", async ({
  browser,
  baseURL,
}) => {
  setStatus("paid");
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await open(buyer, `/orders/${technicsOrderId()}`);
  sql(
    "UPDATE users SET suspended_at = now() WHERE email = 'priya@example.com'",
  );
  await main(buyer).getByRole("radio", { name: "5 stars" }).check();
  await comment(buyer).fill("Great.");
  await post(buyer).click();
  await expect(main(buyer)).toContainText("Your account is suspended.");
  await expect(comment(buyer)).toHaveValue("Great.");
  expect(ratingCount()).toBe(0);
  await buyer.context().close();
});

test("a comment with HTML in it shows as plain text", async ({
  browser,
  baseURL,
}) => {
  setStatus("paid");
  const words = "<b>Great</b> <img src=x onerror=alert(1)> & quick";
  const buyer = await pageFor(browser, baseURL!, "priya@example.com");
  await open(buyer, `/orders/${technicsOrderId()}`);
  await main(buyer).getByRole("radio", { name: "5 stars" }).check();
  await comment(buyer).fill(words);
  await post(buyer).click();
  await expect(main(buyer).getByRole("status")).toBeVisible();

  await open(buyer, theoProfile());
  await expect(main(buyer).getByText(words, { exact: true })).toBeVisible();
  await expect(main(buyer).locator("b")).toHaveCount(0);
  await expect(main(buyer).locator('img[src="x"]')).toHaveCount(0);
  await buyer.context().close();
});
