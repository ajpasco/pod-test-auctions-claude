import { execFileSync } from "node:child_process";
import { expect, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

const HAS_BID = "This auction has a bid, so it can't be changed.";
const BIKE = "1982 Masi Gran Criterium";
const shots = "../.pod/screenshots/STR-23";

/** Runs a statement on the tests' own database. */
function runSql(statement: string) {
  const code =
    "import os, psycopg, sys\n" +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])';
  execFileSync("uv", [
    "run",
    "--quiet",
    "--directory",
    "../api",
    "python",
    "-c",
    code,
    statement,
  ]);
}

/** Changes the auction of sample lot 1312, Theo's scheduled bicycle. */
const changeBike = (values: string) =>
  runSql(
    `UPDATE auctions SET ${values} FROM listings
       WHERE listings.id = listing_id AND lot_number = 1312`,
  );

const main = (page: Page) => page.getByRole("main");
const bikeRow = (page: Page) =>
  main(page).getByRole("listitem").filter({ hasText: BIKE });
const confirm = (page: Page) =>
  page.getByRole("dialog", { name: "Cancel this listing?" });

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

/** Opens My listings as Theo, and asks to cancel the bicycle. */
async function askToCancel(page: Page) {
  await page.goto("/my-listings");
  await page.waitForLoadState("networkidle");
  await bikeRow(page).getByRole("button", { name: "Cancel" }).click();
  await expect(confirm(page)).toBeVisible();
}

test.beforeEach(async ({ context, baseURL }) => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
  await signIn(context, baseURL!, "theo@example.com");
});

test("a scheduled listing is cancelled after the seller confirms", async ({
  page,
}) => {
  await askToCancel(page);
  await expect(confirm(page)).toContainText(
    `${BIKE} will show as Cancelled. You can't reopen it.`,
  );
  await checkScreens(page, "after-confirm");

  await confirm(page).getByRole("button", { name: "Cancel listing" }).click();
  await expect(confirm(page)).toBeHidden();
  await expect(bikeRow(page)).toContainText("Cancelled");
  await expect(
    bikeRow(page).getByRole("button", { name: "Cancel" }),
  ).toHaveCount(0);
  await expect(bikeRow(page).getByRole("link", { name: "Edit" })).toHaveCount(
    0,
  );
  await checkScreens(page, "after-list");

  // It stays Cancelled after a reload, and leaves the scheduled view.
  await page.reload();
  await expect(bikeRow(page)).toContainText("Cancelled");
  await page.goto("/?show=scheduled");
  await expect(
    main(page).getByRole("link", { name: new RegExp(BIKE) }),
  ).toHaveCount(0);

  // Its page stays, where nobody can bid.
  await page.goto("/lots/1312");
  await expect(page.getByRole("heading", { name: BIKE })).toBeVisible();
  await expect(
    page.getByText("Cancelled", { exact: true }).first(),
  ).toBeVisible();
  await expect(page.getByText("This auction was cancelled.")).toBeVisible();
  await expect(page.getByRole("button", { name: /bid/i })).toHaveCount(0);
  await checkScreens(page, "after-lot");
});

test("a live listing is cancelled, and its log ends with the cancellation", async ({
  page,
}) => {
  changeBike(
    "status = 'live', starts_at = now() - interval '1 minute', ends_at = now() + interval '5 days'",
  );
  await askToCancel(page);
  await confirm(page).getByRole("button", { name: "Cancel listing" }).click();
  // The dialog sits in the row and says "will show as Cancelled" (BUG-301).
  await expect(confirm(page)).toBeHidden();
  await expect(bikeRow(page)).toContainText("Cancelled");

  await page.goto("/lots/1312");
  await expect(page.getByText("This auction was cancelled.")).toBeVisible();
  await expect(page.getByText(/Cancelled · Seller/)).toBeVisible();
});

test("Keep listing changes nothing", async ({ page }) => {
  await askToCancel(page);
  await confirm(page).getByRole("button", { name: "Keep listing" }).click();
  await expect(confirm(page)).toBeHidden();
  await expect(bikeRow(page)).toContainText("Scheduled");
  await page.reload();
  await expect(bikeRow(page)).toContainText("Scheduled");
  await expect(
    bikeRow(page).getByRole("button", { name: "Cancel" }),
  ).toBeVisible();
});

test("a bid that arrived first stops the cancellation", async ({ page }) => {
  await askToCancel(page);
  changeBike(
    "status = 'live', starts_at = now() - interval '1 minute', bid_count = 1",
  );
  await confirm(page).getByRole("button", { name: "Cancel listing" }).click();

  const refused = page.getByRole("dialog", {
    name: "Listing can't be changed",
  });
  await expect(refused.getByRole("alert")).toHaveText(HAS_BID);
  await expect(refused.getByRole("link", { name: "View lot" })).toBeVisible();
  await checkScreens(page, "after-refused");
  await page.reload();
  await expect(bikeRow(page)).not.toContainText("Cancelled");
});

test("a listing with bids has no Cancel button", async ({ page }) => {
  changeBike(
    "status = 'live', starts_at = now() - interval '1 minute', bid_count = 1",
  );
  await page.goto("/my-listings");
  await expect(bikeRow(page)).toBeVisible();
  await expect(
    bikeRow(page).getByRole("button", { name: "Cancel" }),
  ).toHaveCount(0);
});

test("Cancel listing on the edit page asks first, then cancels", async ({
  page,
}) => {
  await page.goto("/my-listings");
  await bikeRow(page).getByRole("link", { name: "Edit" }).click();
  const save = main(page).getByRole("button", { name: "Save changes" });
  await expect(save).toBeVisible();
  await main(page)
    .getByRole("button", { name: "Cancel listing", exact: true })
    .click();
  await expect(confirm(page)).toContainText(
    `${BIKE} will show as Cancelled. You can't reopen it.`,
  );
  await confirm(page).getByRole("button", { name: "Keep listing" }).click();
  await expect(confirm(page)).toBeHidden();
  await checkScreens(page, "after-edit");

  await main(page)
    .getByRole("button", { name: "Cancel listing", exact: true })
    .click();
  await confirm(page).getByRole("button", { name: "Cancel listing" }).click();
  await expect(page).toHaveURL(/\/my-listings$/);
  await expect(bikeRow(page)).toContainText("Cancelled");
});

test("a cancelled listing's one-entry log says so in the singular", async ({
  page,
}) => {
  await askToCancel(page);
  await confirm(page).getByRole("button", { name: "Cancel listing" }).click();
  await expect(bikeRow(page)).toContainText("Cancelled");
  await page.goto("/lots/1312");
  await expect(page.getByText("Showing 1 entry.")).toBeVisible();
});
