import { execFileSync } from "node:child_process";
import { expect, type Page, test } from "@playwright/test";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

const HAS_BID = "This auction has a bid, so it can't be changed.";
const LOCKED =
  "The starting price, start time and length are fixed once a listing is live. " +
  "To change them, cancel and list again.";

// The seller is in New York, and the computer that runs the tests may not be.
test.use({ timezoneId: "America/New_York" });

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

const goLive = () =>
  changeBike(
    "status = 'live', starts_at = now() - interval '1 minute', ends_at = now() + interval '5 days'",
  );

const main = (page: Page) => page.getByRole("main");
const field = (page: Page, name: string) =>
  main(page).getByLabel(name, { exact: true });
const save = (page: Page) =>
  main(page).getByRole("button", { name: "Save changes" });

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme });
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 });
      await checkScreen(page);
    }
  }
  await page.emulateMedia({ colorScheme: "light" });
  await page.setViewportSize({ width: 1280, height: 800 });
}

/** Opens the bicycle's edit page from My listings, as Theo. */
async function editBike(page: Page) {
  await page.goto("/my-listings");
  await page.waitForLoadState("networkidle");
  const row = main(page)
    .getByRole("listitem")
    .filter({ hasText: "1982 Masi Gran Criterium" });
  await row.getByRole("link", { name: "Edit" }).click();
  await expect(
    page.getByRole("heading", { name: "Edit listing", level: 1 }),
  ).toBeVisible();
  await expect(page).toHaveTitle("Edit listing · Lotline");
  await page.waitForLoadState("networkidle");
}

test.beforeEach(async ({ context, baseURL }) => {
  runSql("TRUNCATE users, rate_limits CASCADE");
  loadSampleData();
  await signIn(context, baseURL!, "theo@example.com");
});

test("a live listing with no bids gets a new title, and the lot and search show it", async ({
  page,
}) => {
  goLive();
  await editBike(page);
  await expect(main(page)).toContainText(
    "1982 Masi Gran Criterium · Live, no bids",
  );
  await expect(field(page, "Title")).toHaveValue("1982 Masi Gran Criterium");
  for (const name of ["Starting price", "Length", "Start time"]) {
    await expect(field(page, name)).toBeDisabled();
  }
  await expect(field(page, "Starting price")).toHaveValue("$900");
  await expect(main(page).getByText(LOCKED)).toBeVisible();
  await checkScreens(page);

  await field(page, "Title").fill("1982 Masi Gran Criterium, restored");
  await save(page).click();
  await expect(main(page).getByText("Changes saved.")).toBeVisible();

  await page.goto("/lots/1312");
  await expect(
    page.getByRole("heading", { name: "1982 Masi Gran Criterium, restored" }),
  ).toBeVisible();
  await page.goto("/?q=restored");
  await expect(
    page.getByRole("link", { name: /1982 Masi Gran Criterium, restored/ }),
  ).toBeVisible();
});

test("a scheduled listing changes its start, price and length", async ({
  page,
}) => {
  await editBike(page);
  await expect(main(page)).toContainText(
    "1982 Masi Gran Criterium · Scheduled",
  );
  await expect(field(page, "Starting price")).toBeEnabled();
  await expect(main(page).getByText(LOCKED)).toHaveCount(0);
  await checkScreens(page);

  const start = new Date(Date.now() + 2 * 24 * 3600_000);
  const day = (part: number) => String(part).padStart(2, "0");
  const local = `${start.getFullYear()}-${day(start.getMonth() + 1)}-${day(start.getDate())}T19:05`;
  await field(page, "Start time").fill(local);
  await field(page, "Starting price").fill("$950");
  await field(page, "Length").selectOption("7");
  await save(page).click();
  await expect(main(page).getByText("Changes saved.")).toBeVisible();

  await page.goto("/my-listings");
  const row = main(page)
    .getByRole("listitem")
    .filter({ hasText: "1982 Masi Gran Criterium" });
  await expect(row).toContainText("$950");
  await expect(row).toContainText("7:05 PM");
});

test("a bid that arrived first stops the change", async ({ page }) => {
  goLive();
  await editBike(page);
  await field(page, "Title").fill("Masi, sold?");
  changeBike("bid_count = 1");
  await save(page).click();
  const dialog = page.getByRole("dialog", { name: "Changes not saved" });
  await expect(dialog.getByRole("alert")).toHaveText(HAS_BID);
  await checkScreens(page);
  await dialog.getByRole("link", { name: "View lot" }).click();
  await expect(page).toHaveURL("/lots/1312");
  await expect(
    page.getByRole("heading", { name: "1982 Masi Gran Criterium" }),
  ).toBeVisible();
});

test("going live while the form is open locks the terms and keeps what was typed", async ({
  page,
}) => {
  await editBike(page);
  await field(page, "Title").fill("Masi Gran Criterium, 56 cm");
  await field(page, "Starting price").fill("$800");
  goLive();
  await save(page).click();
  await expect(
    main(page).getByRole("alert").filter({ hasText: LOCKED }),
  ).toBeVisible();
  await expect(field(page, "Title")).toHaveValue("Masi Gran Criterium, 56 cm");
  await expect(field(page, "Starting price")).toBeDisabled();
  await expect(field(page, "Starting price")).toHaveValue("$900");
  await checkScreens(page);

  await save(page).click();
  await expect(main(page).getByText("Changes saved.")).toBeVisible();
  await page.goto("/lots/1312");
  await expect(
    page.getByRole("heading", { name: "Masi Gran Criterium, 56 cm" }),
  ).toBeVisible();
});

test("removing every photo is refused", async ({ page }) => {
  await editBike(page);
  await main(page).getByRole("button", { name: "Remove photo 1" }).click();
  await expect(main(page).getByText("Add 1 to 8 photos.")).toBeVisible();
  await expect(
    main(page).getByRole("button", { name: "Remove photo 1" }),
  ).toBeVisible();
  await save(page).click();
  await expect(main(page).getByText("Changes saved.")).toBeVisible();
  await checkScreens(page);
});

test("another seller cannot open the edit page", async ({
  page,
  context,
  baseURL,
}) => {
  await editBike(page);
  const address = page.url();
  await context.clearCookies();
  await signIn(context, baseURL!, "priya@example.com");
  await page.goto(address);
  await expect(page.getByRole("heading", { name: "Edit listing" })).toHaveCount(
    0,
  );
  await expect(page.getByText("1982 Masi Gran Criterium")).toHaveCount(0);
});

test("a listing with bids has no Edit button", async ({ page }) => {
  await page.goto("/my-listings");
  const row = main(page)
    .getByRole("listitem")
    .filter({ hasText: "Leica M6 Classic" });
  await expect(row).toBeVisible();
  await expect(row.getByRole("link", { name: "Edit" })).toHaveCount(0);
});

test("a locked start sits in the left column, as the mockup draws it", async ({
  page,
}) => {
  goLive();
  await editBike(page);
  const box = async (name: string) => (await field(page, name).boundingBox())!;
  const [price, length, start] = [
    await box("Starting price"),
    await box("Length"),
    await box("Start time"),
  ];
  // Lined up with Starting price, on the row below it (STR-22 QA D2).
  expect(Math.abs(start.x - price.x)).toBeLessThan(4);
  expect(
    Math.abs(start.x + start.width - (price.x + price.width)),
  ).toBeLessThan(4);
  expect(start.y).toBeGreaterThan(length.y + length.height);
  await page.setViewportSize({ width: 390, height: 800 });
  expect(
    Math.abs(
      (await box("Start time")).width - (await box("Starting price")).width,
    ),
  ).toBeLessThan(4);
});
