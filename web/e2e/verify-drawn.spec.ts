import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { expect, type Locator, type Page, test } from "@playwright/test";
import { truncate } from "./support/database.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData, signIn } from "./support/session.ts";

// STR-78: screens as the mockup draws them. "Checking the result" has no close button and sets its
// running line in a grey panel (BUG-166, BUG-271, #v-checking). "Cancel this listing?" and "Your
// listing is published" have no close button (BUG-272, #s-cancel, #s-published). Verify a bid's
// column is 472 pixels wide; a closed receipt shows its code only in its marked entry, and its
// **Verify result** runs the checks at once (BUG-251, #b-verify, #v-receipt). On a phone, "Check
// your email" and a used or expired link put the icon 16 pixels below the header and the text 16
// from the sides (BUG-47, #v-check, #v-confirm-expired). Escape closes every dialog (REQ-14 AC5).

const technics = "Technics SL-1200 MK2";
const shots = "../.pod/screenshots/STR-78";
// `before` while the code is as it was, `after` once this story is built.
const when = process.env.STR78_SHOTS ?? "after";

test.use({ timezoneId: "America/New_York" });

/** Runs a statement on the tests' own database, and returns the first value of a query. */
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

/** The receipt code of bid `bid` on lot `lot`. */
const codeOf = (lot: number, bid: number) =>
  sql(
    `SELECT bids.receipt_code FROM bids JOIN auctions ON auctions.id = bids.auction_id
       JOIN listings ON listings.id = auctions.listing_id
       WHERE listings.lot_number = ${lot} AND bids.sequence = ${bid}`,
  );

async function box(locator: Locator) {
  const found = await locator.boundingBox();
  expect(found, "the element is on the screen").not.toBeNull();
  return found!;
}

/** A colour token's value as the browser computes it, from styles/tokens.css. */
function token(page: Page, name: string) {
  return page.evaluate((name) => {
    const probe = document.createElement("span");
    probe.style.setProperty("background-color", `var(${name})`);
    document.body.append(probe);
    const value = getComputedStyle(probe).backgroundColor;
    probe.remove();
    return value;
  }, name);
}

const background = (locator: Locator) =>
  locator.evaluate((element) => getComputedStyle(element).backgroundColor);

/** Each width, in light and dark, with a screenshot of 1280 and 390 in light. */
async function checkScreens(page: Page, name: string) {
  for (const [width, label] of [
    [1280, "desktop"],
    [390, "phone"],
  ] as const) {
    await page.setViewportSize({ width, height: 900 });
    for (const colorScheme of ["dark", "light"] as const) {
      await page.emulateMedia({ colorScheme });
      if (when === "after") await checkScreen(page);
    }
    await page.screenshot({
      path: `${shots}/${when}-${name}-${label}.png`,
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1280, height: 900 });
}

const noClose = (dialog: Locator) =>
  expect(
    dialog.getByRole("button", { name: "Close", exact: true }),
  ).toHaveCount(0);

test.beforeEach(() => {
  truncate("users, rate_limits CASCADE");
  loadSampleData();
});

test.describe("Checking the result", () => {
  const checking = (page: Page) =>
    page.getByRole("dialog", { name: "Checking the result" });

  /** Opens lot 1254 and chooses Verify result, with the saved log held back. Gives its release. */
  async function startSlow(page: Page) {
    let release = () => {};
    const held = new Promise<void>((resolve) => (release = resolve));
    await page.route("**/api/auctions/*/log/file", async (route) => {
      await held;
      await route.continue();
    });
    await page.goto("/lots/1254");
    await page.waitForLoadState("networkidle");
    await page
      .getByRole("dialog", { name: technics })
      .getByRole("button", { name: "Verify result" })
      .click();
    await expect(checking(page)).toBeVisible();
    return release;
  }

  test("a slow log at 1280 and 390: no close button, and the running line in a grey panel", async ({
    page,
  }) => {
    const release = await startSlow(page);
    const dialog = checking(page);
    const running = dialog.getByRole("status");
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 });
      await noClose(dialog);
      await expect(running).toContainText("Running the checks in your browser");
      expect(await background(running)).toBe(await token(page, "--soft"));
      // The spinner sits inside the panel, on its left, as v-checking draws it.
      const panel = await box(running);
      const spinner = await box(
        running.locator('[aria-hidden="true"]').first(),
      );
      expect(spinner.x).toBeGreaterThanOrEqual(panel.x + 12);
      expect(spinner.y).toBeGreaterThan(panel.y);
      expect(spinner.y + spinner.height).toBeLessThan(panel.y + panel.height);
      // The panel spans the dialog's text column.
      const about = await box(dialog.getByText(`${technics} · Lot 1254`));
      expect(Math.abs(panel.x - about.x)).toBeLessThan(1);
    }
    await checkScreens(page, "checking");
    release();
    await expect(
      page.getByRole("dialog", { name: "Result verified" }),
    ).toBeVisible();
  });

  test("Escape while checking closes it, and no result follows", async ({
    page,
  }) => {
    const release = await startSlow(page);
    await page.keyboard.press("Escape");
    await expect(checking(page)).toHaveCount(0);
    const answered = page.waitForResponse("**/api/auctions/*/log/file");
    release();
    await answered;
    await page.waitForTimeout(500);
    await expect(
      page.getByRole("dialog", { name: /Result verified|Check failed/ }),
    ).toHaveCount(0);
  });

  test("in the dark setting the panel is the dark grey token", async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    const release = await startSlow(page);
    const running = checking(page).getByRole("status");
    const soft = await token(page, "--soft");
    expect(soft).not.toBe(await token(page, "--bg"));
    expect(await background(running)).toBe(soft);
    release();
  });
});

test.describe("the seller’s dialogs", () => {
  test.beforeEach(async ({ context, baseURL }) => {
    await signIn(context, baseURL!, "theo@example.com");
  });

  test("“Cancel this listing?” has no close button at 1280 and 390, and Escape closes it", async ({
    page,
  }) => {
    await page.goto("/my-listings");
    await page.waitForLoadState("networkidle");
    const row = page
      .getByRole("main")
      .getByRole("listitem")
      .filter({ hasText: "1982 Masi Gran Criterium" });
    const confirm = page.getByRole("dialog", { name: "Cancel this listing?" });
    await row.getByRole("button", { name: "Cancel" }).click();
    await expect(confirm).toBeVisible();
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 });
      await noClose(confirm);
      await expect(
        confirm.getByRole("button", { name: "Keep listing" }),
      ).toBeVisible();
    }
    await checkScreens(page, "cancel");
    await page.keyboard.press("Escape");
    await expect(confirm).toHaveCount(0);
    expect(
      sql(
        "SELECT a.status FROM auctions a JOIN listings l ON l.id = a.listing_id WHERE l.lot_number = 1312",
      ),
    ).toBe("scheduled");

    await row.getByRole("button", { name: "Cancel" }).click();
    await confirm.getByRole("button", { name: "Keep listing" }).click();
    await expect(confirm).toHaveCount(0);
  });

  test("“Your listing is published” has no close button at 1280 and 390; Escape and See my listings close it", async ({
    page,
  }) => {
    const published = page.getByRole("dialog", {
      name: "Your listing is published",
    });
    async function publish() {
      await page.goto("/sell");
      sql(
        "UPDATE listings SET title = 'Leica M6 Classic', description = '1986 body in black chrome.', " +
          "category = 'Cameras', location = 'Minneapolis, MN', starting_price_cents = 242500, " +
          "length_days = 3, starts_at = date_trunc('minute', now()) + interval '2 days' WHERE status = 'draft'",
      );
      sql(
        "INSERT INTO listing_photos (listing_id, position, upload_key, checked_at, small_key, " +
          "medium_key, large_key) SELECT draft.id, 1, 'uploads/test-' || draft.id, now(), small_key, medium_key, " +
          "large_key FROM listings draft, listing_photos JOIN listings lot ON lot.id = listing_id " +
          "WHERE draft.status = 'draft' AND lot.lot_number = 1268",
      );
      await page.reload();
      await page.waitForLoadState("networkidle");
      await page
        .getByRole("main")
        .getByRole("button", { name: "Preview" })
        .click();
      await page
        .getByRole("dialog")
        .getByRole("button", { name: "Publish" })
        .click();
      await expect(published).toBeVisible();
    }

    await publish();
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 });
      await noClose(published);
      await expect(
        published.getByRole("link", { name: "See my listings" }),
      ).toBeVisible();
    }
    await checkScreens(page, "published");
    await page.keyboard.press("Escape");
    await expect(published).toHaveCount(0);

    await publish();
    await published.getByRole("link", { name: "See my listings" }).click();
    await expect(page).toHaveURL(/\/my-listings$/);
    await expect(published).toHaveCount(0);
  });
});

test.describe("Verify a bid", () => {
  const field = (page: Page) =>
    page.getByRole("textbox", { name: "Receipt code" });
  const found = (page: Page) =>
    page.getByRole("dialog", { name: "Receipt found" });

  async function enter(page: Page, code: string) {
    await page.goto("/verify");
    await page.waitForLoadState("networkidle");
    await field(page).fill(code);
    await page.getByRole("button", { name: "Check receipt" }).click();
    await expect(found(page)).toBeVisible();
  }

  test("the column is 472 pixels wide at 1280, and fills the page at 390", async ({
    page,
    context,
    baseURL,
  }) => {
    await signIn(context, baseURL!, "priya@example.com");
    await page.goto("/verify");
    await page.waitForLoadState("networkidle");
    const column = page.getByRole("main").locator("form");
    const heading = page.getByRole("heading", {
      name: "Verify a bid",
      level: 1,
    });
    await page.setViewportSize({ width: 1280, height: 900 });
    expect(Math.round((await box(column)).width)).toBe(472);
    expect(Math.round((await box(heading)).x)).toBe(
      Math.round((await box(column)).x),
    );
    await page.setViewportSize({ width: 390, height: 900 });
    const narrow = await box(column);
    expect(Math.round(narrow.x)).toBe(16);
    expect(Math.round(narrow.width)).toBe(390 - 32);
    await checkScreens(page, "verify");
  });

  test("a Technics code shows the code only in its marked entry, at 1280 and 390", async ({
    page,
  }) => {
    const code = codeOf(1254, 9);
    await enter(page, code);
    const dialog = found(page);
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 });
      // The one element with the code's test id is the marked entry's, not a copy box.
      await expect(dialog.getByTestId("receipt-code")).toHaveCount(1);
      await expect(dialog.getByRole("button", { name: /^Copy/ })).toHaveCount(
        0,
      );
      const marked = dialog
        .getByRole("list", { name: "Its place in the bid log" })
        .getByRole("listitem")
        .filter({ hasText: "This receipt" });
      await expect(marked).toContainText(code);
      await expect(marked.getByTestId("receipt-code")).toHaveText(code);
      // The code appears once in the dialog: in the marked entry.
      await expect(dialog.getByText(code, { exact: true })).toHaveCount(1);
    }
    await checkScreens(page, "closed-receipt");
  });

  test("its Verify result runs the checks at once, with no lot dialog", async ({
    page,
  }) => {
    await enter(page, codeOf(1254, 9));
    let release = () => {};
    const held = new Promise<void>((resolve) => (release = resolve));
    await page.route("**/api/auctions/*/log/file", async (route) => {
      await held;
      await route.continue();
    });
    await found(page).getByRole("button", { name: "Verify result" }).click();
    const checking = page.getByRole("dialog", { name: "Checking the result" });
    await expect(checking).toBeVisible();
    await expect(checking).toContainText(`${technics} · Lot 1254`);
    await noClose(checking);
    release();
    const result = page.getByRole("dialog", { name: "Result verified" });
    await expect(result).toBeVisible();
    await expect(result).toContainText(/Winner\s*Bidder 4/);
    await expect(result).toContainText(/Final price\s*\$780/);
    await expect(
      result.getByRole("list", { name: "Checks" }).getByRole("listitem"),
    ).toHaveCount(5);
    await expect(result).not.toContainText("Fail");
    await expect(page.getByRole("dialog", { name: technics })).toHaveCount(0);
    await expect(page).toHaveURL(/\/verify$/);
    await checkScreens(page, "receipt-verified");
  });

  test("a live receipt keeps its copy box", async ({ page }) => {
    const code = codeOf(1308, 12);
    await enter(page, code);
    const dialog = found(page);
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 });
      await expect(dialog.getByTestId("receipt-code")).toHaveText(code);
      await expect(dialog.getByRole("button", { name: /^Copy/ })).toBeVisible();
      await expect(
        dialog.getByRole("button", { name: "Verify result" }),
      ).toHaveCount(0);
    }
    await checkScreens(page, "live-receipt");
  });
});

test.describe("the email link pages at 390", () => {
  const main = (page: Page) => page.getByRole("main");

  /** The icon 16 pixels below the header, and the heading and text 16 from each side. */
  async function expectPhoneSpacing(
    page: Page,
    heading: RegExp,
    sentence: RegExp,
  ) {
    await page.setViewportSize({ width: 390, height: 900 });
    const header = await box(page.getByRole("banner"));
    const icon = await box(main(page).locator("svg").first());
    expect(Math.round(icon.y - (header.y + header.height))).toBe(16);
    for (const text of [
      main(page).getByRole("heading", { name: heading }),
      main(page).getByText(sentence),
    ]) {
      const shown = await box(text);
      expect(Math.round(shown.x)).toBe(16);
      expect(Math.round(390 - (shown.x + shown.width))).toBe(16);
    }
  }

  test.beforeEach(() => {
    sql(
      "UPDATE users SET email_confirmed_at = NULL WHERE email = 'priya@example.com'",
    );
  });

  test("“Check your email”", async ({ page, context, baseURL }) => {
    await signIn(context, baseURL!, "priya@example.com");
    await page.goto("/check-email");
    await page.waitForLoadState("networkidle");
    await expect(
      main(page).getByRole("heading", { name: "Check your email" }),
    ).toBeVisible();
    await expectPhoneSpacing(page, /^Check your email$/, /^We sent a link to /);
    await checkScreens(page, "check-email");
  });

  test("a used or expired confirmation link", async ({ page }) => {
    const token = "expired-str-78";
    const hash = createHash("sha256").update(token).digest("hex");
    sql(
      `INSERT INTO account_tokens (kind, token_hash, user_id, expires_at)
       SELECT 'confirm_email', '${hash}', id, now() - interval '1 hour'
       FROM users WHERE email = 'priya@example.com'`,
    );
    await page.goto(`/confirm-email?token=${token}`);
    await page.waitForLoadState("networkidle");
    const heading = /^This link won.t work$/;
    await expect(
      main(page).getByRole("heading", { name: heading }),
    ).toBeVisible();
    await expectPhoneSpacing(
      page,
      heading,
      /^This confirmation link has been used or has expired/,
    );
    await checkScreens(page, "confirm-expired");
  });
});
