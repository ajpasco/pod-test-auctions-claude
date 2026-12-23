import { execFileSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { expect, type Locator, type Page, test } from "@playwright/test";
import { failed } from "../lib/messages.ts";
import { checkScreen } from "./support/screen-check.ts";
import { loadSampleData } from "./support/session.ts";

// STR-34: a failed check names the entry, and the bid log marks it. The sample data's Technics sale
// (lot 1254) has nine bids, maximums $400 to $790; bin/tamper spoils it as a changed database would.
const technics = "Technics SL-1200 MK2";
const root = new URL("../../", import.meta.url).pathname;
const CHECKS = {
  chain: "Entries are unbroken and in order",
  seals: /maximums? match(es)? (their|its) seals?/i,
  rules: "The rules give the same winner and price",
  late: "No bids after the end",
  seller: "No bids from the seller",
} as const;
type Check = keyof typeof CHECKS;

test.use({ timezoneId: "America/New_York" });

function sql(statement: string) {
  execFileSync("uv", [
    "run",
    "--quiet",
    "--directory",
    "../api",
    "python",
    "-c",
    "import os, psycopg\n" +
      `psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(${JSON.stringify(statement)})`,
  ]);
}

/** Spoils the Technics sale with the local-only command. */
function tamper(...change: string[]) {
  execFileSync("bin/tamper", ["1254", ...change], { cwd: root });
}

async function verify(page: Page) {
  await page.goto("/lots/1254");
  await page.waitForLoadState("networkidle");
  await page
    .getByRole("dialog", { name: technics })
    .getByRole("button", { name: "Verify result" })
    .click();
  const dialog = page.getByRole("dialog", {
    name: /Result verified|Check failed/,
  });
  await expect(dialog).toBeVisible();
  return dialog;
}

const check = (dialog: Locator, name: Check) =>
  dialog
    .getByRole("list", { name: "Checks" })
    .getByRole("listitem")
    .filter({ hasText: CHECKS[name] });

/** Each check says Pass or Fail in words, and exactly the ones named fail. */
async function expectFailed(dialog: Locator, failing: Check[]) {
  await expect(dialog).toHaveAccessibleName("Check failed");
  await expect(
    dialog.getByRole("list", { name: "Checks" }).getByRole("listitem"),
  ).toHaveCount(5);
  for (const name of Object.keys(CHECKS) as Check[]) {
    await expect(check(dialog, name), name).toContainText(
      failing.includes(name) ? "Fail" : "Pass",
    );
  }
}

async function openLog(page: Page, dialog: Locator) {
  await dialog.getByRole("button", { name: "View bid log" }).click();
  const log = page.getByRole("dialog", { name: "Bid log" });
  await expect(log).toBeVisible();
  // Every entry, so that the marks on earlier pages show too.
  const more = log.getByRole("button", { name: "Show earlier bids" });
  await expect(entries(log).first()).toBeVisible();
  while (await more.isVisible()) {
    const shown = await entries(log).count();
    await more.click();
    // The button goes once the last page is here, so look again only after a page arrives.
    await expect(entries(log)).not.toHaveCount(shown);
  }
  return log;
}

const entries = (log: Locator) =>
  log.getByRole("list", { name: "Bid log" }).getByRole("listitem");
const entry = (log: Locator, text: string | RegExp) =>
  entries(log).filter({ hasText: text });
const marked = (log: Locator) => entries(log).and(log.locator("[data-marked]"));

async function checkScreens(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    for (const colorScheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme });
      await checkScreen(page);
    }
  }
  await page.emulateMedia({ colorScheme: "light" });
  await page.setViewportSize({ width: 1280, height: 900 });
}

async function download(page: Page, from: Locator) {
  const [file] = await Promise.all([
    page.waitForEvent("download"),
    from.getByRole("button", { name: "Save log" }).click(),
  ]);
  return JSON.parse(await readFile((await file.path())!, "utf8"));
}

test.beforeEach(() => {
  sql("TRUNCATE users, rate_limits CASCADE");
  loadSampleData();
});

test("a changed maximum shows Check failed, names the bid, and the log marks it", async ({
  page,
}) => {
  tamper("maximum", "6", "460");
  const dialog = await verify(page);

  await expectFailed(dialog, ["chain", "seals"]);
  await expect(dialog.getByRole("alert")).toHaveText(
    "The log and the recorded result disagree. Bid 6 doesn’t match its seal.",
  );
  await expect(dialog).toContainText(`${technics} · Lot 1254`);
  await expect(dialog).toContainText(/Final fingerprint\s*Not published yet\./);
  await checkScreens(page);

  const log = await openLog(page, dialog);
  await expect(log.getByRole("alert")).toHaveText("Check failed at bid 6.");
  await expect(marked(log)).toHaveCount(1);
  const bid6 = entry(log, "Bid 6");
  await expect(bid6).toHaveAttribute("data-marked");
  await expect(bid6).toContainText(/\$460\s*No match/);
  await expect(entry(log, "Bid 5")).toContainText(/\$600\s*Matches/);
  await checkScreens(page);
});

test("the failed maximum lines up with its badge (BUG-4)", async ({ page }) => {
  tamper("maximum", "6", "460");
  const log = await openLog(page, await verify(page));
  const end = entry(log, "Bid 6").getByText("$460", { exact: true });
  const badge = entry(log, "Bid 6").getByText("No match", { exact: true });
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 });
    const [a, b] = [(await end.boundingBox())!, (await badge.boundingBox())!];
    expect(
      Math.abs(a.y + a.height / 2 - (b.y + b.height / 2)),
      `${width}`,
    ).toBeLessThanOrEqual(1);
  }
});

test("a changed recorded winner fails only the winner-and-price check", async ({
  page,
}) => {
  tamper("winner", "3");
  const dialog = await verify(page);

  await expectFailed(dialog, ["rules"]);
  await expect(dialog.getByRole("alert")).toContainText(
    "The log and the recorded result disagree.",
  );
  await expect(dialog.getByRole("alert")).toContainText("closed entry");

  const log = await openLog(page, dialog);
  await expect(log.getByRole("alert")).toHaveText(
    "Check failed at the closed entry.",
  );
  await expect(marked(log)).toHaveCount(1);
  await expect(entry(log, /Closed/)).toHaveAttribute("data-marked");
  await expect(log).not.toContainText("No match");
});

test("a removed entry is named at the entry after it", async ({ page }) => {
  tamper("remove", "5");
  const dialog = await verify(page);

  await expect(dialog).toHaveAccessibleName("Check failed");
  await expect(check(dialog, "chain")).toContainText("Fail");
  await expect(dialog.getByRole("alert")).toHaveText(
    "The log and the recorded result disagree. The log breaks at bid 6.",
  );

  const log = await openLog(page, dialog);
  await expect(log.getByRole("alert")).toHaveText("Check failed at bid 6.");
  await expect(entry(log, "Bid 5")).toHaveCount(0);
  await expect(marked(log)).toHaveCount(1);
  await expect(entry(log, "Bid 6")).toHaveAttribute("data-marked");
});

test("two changed entries are both named and marked", async ({ page }) => {
  tamper("maximum", "6", "460");
  tamper("maximum", "8", "500");
  const dialog = await verify(page);

  await expectFailed(dialog, ["chain", "seals", "rules"]);
  await expect(dialog.getByRole("alert")).toHaveText(
    "The log and the recorded result disagree. Bids 6 and 8 don’t match their seals.",
  );

  const log = await openLog(page, dialog);
  await expect(log.getByRole("alert")).toHaveText(
    "Check failed at bids 6 and 8.",
  );
  await expect(marked(log)).toHaveCount(2);
  await expect(entry(log, "Bid 6")).toContainText(/\$460\s*No match/);
  await expect(entry(log, "Bid 8")).toContainText(/\$500\s*No match/);
});

test("two changed bid entries in a served log are both marked", async ({
  page,
}) => {
  // The database's log, with two bids' entries changed and their fingerprints left as they were.
  await page.route("**/api/auctions/*/log/file", async (route) => {
    const log = await (await route.fetch()).json();
    for (const each of log.entries) {
      if (each.kind === "bid" && [3, 7].includes(each.data.bid))
        each.data.time += 1000;
    }
    await route.fulfill({ json: log });
  });
  const dialog = await verify(page);

  await expectFailed(dialog, ["chain"]);
  await expect(dialog.getByRole("alert")).toHaveText(
    "The log and the recorded result disagree. The log breaks at bids 3 and 7.",
  );
  const log = await openLog(page, dialog);
  await expect(log.getByRole("alert")).toHaveText(
    "Check failed at bids 3 and 7.",
  );
  await expect(marked(log)).toHaveCount(2);
  await expect(entry(log, "Bid 3")).toHaveAttribute("data-marked");
  await expect(entry(log, "Bid 7")).toHaveAttribute("data-marked");
});

test("View bid log and Save log work after a failure, and the file holds the log as it is", async ({
  page,
}) => {
  tamper("maximum", "6", "460");
  const dialog = await verify(page);
  await expect(dialog).toHaveAccessibleName("Check failed");

  const fromResult = await download(page, dialog);
  const revealed = (file: {
    entries: { kind: string; data: { bids: { maximum: number }[] } }[];
  }) =>
    file.entries
      .find((each) => each.kind === "revealed")!
      .data.bids.map((each) => each.maximum);
  expect(revealed(fromResult)).toEqual([
    400_00, 450_00, 500_00, 550_00, 600_00, 460_00, 700_00, 770_00, 790_00,
  ]);
  expect(fromResult).toMatchObject({
    lot: 1254,
    status: "sold",
    winner: 4,
    price: 780_00,
  });

  const log = await openLog(page, dialog);
  await expect(entries(log)).toHaveCount(12);
  const fromLog = await download(page, log);
  expect(fromLog.entries).toEqual(fromResult.entries);
});

test("a log that cannot be fetched shows the shared message, not Check failed", async ({
  page,
}) => {
  await page.route("**/api/auctions/*/log/file", (route) =>
    route.fulfill({ status: 503, body: "" }),
  );
  await page.goto("/lots/1254");
  await page.waitForLoadState("networkidle");
  await page
    .getByRole("dialog", { name: technics })
    .getByRole("button", { name: "Verify result" })
    .click();

  const dialog = page.getByRole("dialog", { name: "Checking the result" });
  await expect(dialog).toContainText(failed);
  await expect(page.getByRole("dialog", { name: "Check failed" })).toHaveCount(
    0,
  );
  await expect(page.getByText("Check failed")).toHaveCount(0);
  await expect(dialog.getByRole("button", { name: "Try again" })).toBeVisible();
});
