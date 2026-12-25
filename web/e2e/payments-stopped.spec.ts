import { execFileSync } from "node:child_process";
import { expect, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// The Stripe key points to another account, so payments are stopped (REQ-8 AC10, BUG-256). The
// sample Technics sale, lot 1254, which Priya won from Theo at $780, says why in place of Pay.
const shots = "../.pod/screenshots/BUG-256";
const stopped =
  "Payments are stopped because the app's payment account changed. The team has been told." +
  " This order won't turn Unpaid while payments are stopped, and your time to pay moves on by" +
  " the length of the stop.";

test.use({ timezoneId: "America/New_York" });

/** Runs a statement on the tests' own database, and gives the first column of each row. */
function query(statement: string) {
  return execFileSync(
    "uv",
    [
      "run",
      "--quiet",
      "--directory",
      "../api",
      "python",
      "-c",
      "import os, psycopg, sys\n" +
        'rows = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
        "print('\\n'.join(str(row[0]) for row in (rows.fetchall() if rows.description else [])))",
      statement,
    ],
    { encoding: "utf8" },
  )
    .trim()
    .split("\n")
    .filter(Boolean);
}

const technicsOrder = () =>
  query(
    "SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id" +
      " JOIN listings ON listings.id = listing_id WHERE lot_number = 1254",
  )[0]!;

const main = (page: Page) => page.getByRole("main");

/** Stopped since now: the account first seen is another one than the running key's. */
function stopPayments() {
  query(
    "INSERT INTO stripe_accounts (id, account, stopped_at)" +
      " VALUES (1, 'acct_local_another-sandbox:test', now())",
  );
}

test.beforeEach(() => {
  truncate("users, rate_limits, stripe_accounts CASCADE");
  loadSampleData();
});

test.afterEach(() => {
  truncate("stripe_accounts");
});

test("the buyer's order says why payments are stopped, in place of Pay", async ({
  page,
  context,
  baseURL,
}) => {
  stopPayments();
  await signIn(context, baseURL!, "priya@example.com");
  await page.goto(`/orders/${technicsOrder()}`);
  await page.waitForLoadState("networkidle");

  await expect(
    main(page).getByText("Awaiting payment", { exact: true }),
  ).toBeVisible();
  await expect(main(page).getByRole("alert")).toHaveText(stopped);
  await expect(main(page).getByRole("button", { name: /Pay/ })).toHaveCount(0);
  await expect(main(page)).toContainText("Pay by");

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
      path: `${shots}/after-stopped-${label}.png`,
      fullPage: true,
    });
  }
});

test("Pay says why when payments stop while the order is open", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, "priya@example.com");
  await page.goto(`/orders/${technicsOrder()}`);
  await page.waitForLoadState("networkidle");
  stopPayments();

  await main(page).getByRole("button", { name: "Pay $780" }).click();
  await expect(main(page).getByRole("alert")).toHaveText(stopped);
  expect(page.url()).toContain("/orders/");
});
