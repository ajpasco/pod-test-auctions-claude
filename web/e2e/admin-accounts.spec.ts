import { execFileSync } from "node:child_process";
import { type Browser, expect, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// STR-49: an admin finds an account, and suspends or restores it with a reason
// (docs/mockup.html#a-accounts, #a-suspend, #a-restore). A suspended person can sign in and pay,
// but can't bid, sell or rate (REQ-11 AC6). Emails show in the monospaced face (STR-75).

const root = new URL("../../", import.meta.url).pathname;
const shots = "../.pod/screenshots/STR-49";
const THEO = "Theo Lindqvist";
const PRIYA = "Priya Raman";
const NO_REASON = "Give a reason of up to 500 characters.";
const REASON = "Listed items of unknown origin twice.";
const SUSPENDED = "Your account is suspended.";

/** Runs a query on the tests' own database, and gives the first value of its first row. */
function sql(statement: string) {
  const code =
    "import os, psycopg, sys\n" +
    'done = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
    "row = done.fetchone() if done.description else None\n" +
    "print(row[0] if row else '')";
  return execFileSync(
    "uv",
    [
      "run",
      "--quiet",
      "--directory",
      "../api",
      "python",
      "-c",
      code,
      statement,
    ],
    { encoding: "utf8" },
  ).trim();
}

const statusOf = (lot: number) =>
  sql(
    `SELECT auctions.status FROM auctions JOIN listings ON listings.id = listing_id
       WHERE lot_number = ${lot}`,
  );

const main = (page: Page) => page.getByRole("main");
const rows = (page: Page) => main(page).getByRole("listitem");
const row = (page: Page, name: string) => rows(page).filter({ hasText: name });
const box = (page: Page) => page.getByLabel("Display name or email");
const dialog = (page: Page, name: string) => page.getByRole("dialog", { name });
const reason = (page: Page, name: string) =>
  dialog(page, name).getByLabel("Reason");

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page, name?: string) {
  for (const colorScheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme });
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 });
      await checkScreen(page);
      if (name && colorScheme === "light" && width !== 768) {
        await page.screenshot({
          path: `${shots}/${name}-${width === 1280 ? "desktop" : "phone"}.png`,
        });
      }
    }
  }
  await page.emulateMedia({ colorScheme: "light" });
  await page.setViewportSize({ width: 1280, height: 800 });
}

async function search(page: Page, text: string) {
  await box(page).fill(text);
  await box(page).press("Enter");
  await page.waitForLoadState("networkidle");
}

async function open(page: Page) {
  await page.goto("/admin/accounts");
  await page.waitForLoadState("networkidle");
}

async function suspend(page: Page, name: string) {
  await search(page, name);
  await row(page, name).getByRole("button", { name: "Suspend" }).click();
  await reason(page, "Suspend this account?").fill(REASON);
  await dialog(page, "Suspend this account?")
    .getByRole("button", { name: "Suspend account" })
    .click();
  await expect(dialog(page, "Suspend this account?")).toBeHidden();
  await expect(row(page, name)).toContainText("Suspended");
}

async function pageFor(browser: Browser, baseURL: string, email: string) {
  const context = await browser.newContext({ baseURL });
  await signIn(context, baseURL, email);
  return context.newPage();
}

test.beforeEach(async ({ context, baseURL }) => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
  execFileSync("bin/sample-admin", { cwd: root });
  await signIn(context, baseURL!, "admin@example.com");
});

test("an admin finds accounts by part of a name or by email, and the term is in no address", async ({
  page,
}) => {
  const addresses: string[] = [];
  const bodies: string[] = [];
  page.on("request", (request) => {
    addresses.push(request.url());
    if (request.url().includes("/api/admin/accounts/search")) {
      expect(request.method()).toBe("POST");
      bodies.push(request.postData() ?? "");
    }
  });
  await page.goto("/admin/invites");
  const link = page
    .getByRole("navigation", { name: "Admin" })
    .getByRole("link", { name: "Accounts" });
  await link.click();
  await expect(page).toHaveURL("/admin/accounts");
  await expect(page).toHaveTitle("Accounts · Lotline");
  await expect(
    page.getByRole("heading", { name: "Accounts", level: 1 }),
  ).toBeVisible();
  await expect(link).toHaveAttribute("aria-current", "page");
  await page.waitForLoadState("networkidle");
  // Every account, as the mockup shows before a search.
  await expect(row(page, THEO)).toContainText("theo@example.com");
  await expect(row(page, THEO)).toContainText("Active");

  await search(page, "lindq");
  await expect(rows(page)).toHaveCount(1);
  await expect(row(page, THEO)).toBeVisible();
  // The email is in the monospaced face, as a-accounts draws it (STR-75; Opus 5.6 for the founder,
  // msg_8202a9b08cab, under the founder's mockup rule of 2026-12-25).
  const font = (text: string) =>
    main(page)
      .getByText(text, { exact: true })
      .evaluate((element) => getComputedStyle(element).fontFamily);
  const mono = await page.evaluate(() => {
    const probe = document.createElement("span");
    probe.style.fontFamily = "var(--mono)";
    document.body.append(probe);
    const family = getComputedStyle(probe).fontFamily;
    probe.remove();
    return family;
  });
  expect(await font("theo@example.com")).toBe(mono);
  expect(await font(THEO)).not.toBe(mono);
  await checkScreens(page, "after-accounts");

  await search(page, "PRIYA@example.com");
  await expect(rows(page)).toHaveCount(1);
  await expect(row(page, PRIYA)).toContainText("priya@example.com");

  await search(page, "nobody like this");
  await expect(rows(page)).toHaveCount(0);
  await expect(main(page)).toContainText(
    "No accounts match “nobody like this”.",
  );

  expect(bodies.some((body) => body.includes("lindq"))).toBe(true);
  expect(bodies.some((body) => body.includes("PRIYA@example.com"))).toBe(true);
  for (const address of [...addresses, page.url()]) {
    expect(address).not.toContain("lindq");
    expect(decodeURIComponent(address).toLowerCase()).not.toContain("priya@");
    expect(address).not.toContain("nobody");
  }
});

test("a reason is needed, and what was typed stays", async ({ page }) => {
  await open(page);
  await search(page, "lindq");
  await row(page, THEO).getByRole("button", { name: "Suspend" }).click();
  const asking = dialog(page, "Suspend this account?");
  await expect(asking).toContainText(
    `${THEO} won’t be able to bid, sell or rate. Bids already accepted stand, live listings continue, and scheduled listings are cancelled.`,
  );
  await expect(asking).toContainText(
    "The admin log can’t be changed. Leave out names and emails.",
  );
  await asking.getByRole("button", { name: "Suspend account" }).click();
  await expect(asking.getByText(NO_REASON)).toBeVisible();
  await expect(reason(page, "Suspend this account?")).toHaveAttribute(
    "aria-invalid",
    "true",
  );
  await checkScreens(page, "after-reason-missing");

  const long = "x".repeat(501);
  await reason(page, "Suspend this account?").fill(long);
  await asking.getByRole("button", { name: "Suspend account" }).click();
  await expect(asking.getByText(NO_REASON)).toBeVisible();
  await expect(reason(page, "Suspend this account?")).toHaveValue(long);

  // The dialog's own close icon has the same name, so this is the last of the two.
  await asking.getByRole("button", { name: "Close" }).last().click();
  await expect(asking).toBeHidden();
  await expect(row(page, THEO)).toContainText("Active");
  const theoId = sql("SELECT id FROM users WHERE email = 'theo@example.com'");
  expect(
    sql(`SELECT count(*) FROM admin_actions WHERE user_id = ${theoId}`),
  ).toBe("0");
});

test("suspending a seller cancels their scheduled lot, keeps the live one, and is logged", async ({
  page,
}) => {
  await open(page);
  await search(page, "lindq");
  await row(page, THEO).getByRole("button", { name: "Suspend" }).click();
  await reason(page, "Suspend this account?").fill(REASON);
  await checkScreens(page, "after-suspend");
  await dialog(page, "Suspend this account?")
    .getByRole("button", { name: "Suspend account" })
    .click();
  await expect(dialog(page, "Suspend this account?")).toBeHidden();
  await expect(page.getByRole("status")).toHaveText(`${THEO} is suspended.`);
  await expect(row(page, THEO)).toContainText("Suspended");
  await expect(
    row(page, THEO).getByRole("button", { name: "Restore" }),
  ).toBeVisible();
  await expect(
    row(page, THEO).getByRole("button", { name: "Suspend" }),
  ).toHaveCount(0);
  await checkScreens(page, "after-suspended");

  expect(statusOf(1312)).toBe("cancelled");
  expect(statusOf(1304)).toBe("live");

  await page.goto("/admin/log");
  await expect(rows(page).first()).toContainText(`Suspended ${THEO}`);
  await expect(rows(page).first()).toContainText(REASON);
});

test("the suspended person is told so where they bid, sell and rate", async ({
  page,
  browser,
  baseURL,
}) => {
  sql("UPDATE orders SET status = 'paid', paid_at = now()");
  await open(page);
  await suspend(page, PRIYA);
  const order = sql(
    "SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id" +
      " JOIN listings ON listings.id = listing_id WHERE lot_number = 1254",
  );
  const priya = await pageFor(browser, baseURL!, "priya@example.com");

  await priya.goto("/lots/1304");
  await expect(priya.getByText(SUSPENDED)).toBeVisible();
  await expect(priya.getByRole("button", { name: /^Bid/ })).toHaveCount(0);

  await priya.goto("/sell");
  await expect(main(priya).getByRole("alert")).toHaveText(SUSPENDED);

  await priya.goto(`/orders/${order}`);
  await priya.waitForLoadState("networkidle");
  await main(priya).getByRole("radio", { name: "5 stars" }).check();
  await main(priya).getByRole("button", { name: "Post rating" }).click();
  await expect(main(priya)).toContainText(SUSPENDED);
  expect(sql("SELECT count(*) FROM ratings WHERE order_id = " + order)).toBe(
    "0",
  );
  await priya.context().close();
});

test("restoring lets them bid again, and the cancelled lot stays cancelled", async ({
  page,
  browser,
  baseURL,
}) => {
  await open(page);
  await suspend(page, THEO);
  await row(page, THEO).getByRole("button", { name: "Restore" }).click();
  const asking = dialog(page, "Restore this account?");
  await expect(asking).toContainText(
    `${THEO} will be able to bid, sell and rate again.`,
  );
  await reason(page, "Restore this account?").fill(
    "Sent proof of origin for both items.",
  );
  await checkScreens(page, "after-restore");
  await asking.getByRole("button", { name: "Restore account" }).click();
  await expect(asking).toBeHidden();
  await expect(page.getByRole("status")).toHaveText(`${THEO} is restored.`);
  await expect(row(page, THEO)).toContainText("Active");
  await expect(
    row(page, THEO).getByRole("button", { name: "Suspend" }),
  ).toBeVisible();
  expect(statusOf(1312)).toBe("cancelled");

  const theo = await pageFor(browser, baseURL!, "theo@example.com");
  await theo.goto("/sell");
  await expect(main(theo).getByRole("alert")).toHaveCount(0);
  await theo.context().close();
});

test("an admin's own row has no Suspend button", async ({ page }) => {
  await open(page);
  await search(page, "Dana");
  await expect(rows(page)).toHaveCount(1);
  await expect(row(page, "Dana Whitfield").getByRole("button")).toHaveCount(0);
  await expect(row(page, "Dana Whitfield")).toContainText("You");
});

test("an ordinary account is told there is nothing here", async ({
  browser,
  baseURL,
}) => {
  const priya = await pageFor(browser, baseURL!, "priya@example.com");
  const response = await priya.goto("/admin/accounts");
  expect(response?.status()).toBe(404);
  await priya.context().close();
});
