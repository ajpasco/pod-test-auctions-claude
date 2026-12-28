import { execFileSync } from 'node:child_process'
import { type Browser, expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// The bid history in the lot (STR-65, REQ-24). Lot 1308 has 47 bids, its leader Theo is Bidder 1,
// and its price is $128,500. Lot 1254 sold to Priya, Bidder 4, whose $790 maximum is bid 9. Lot
// 1249 closed unsold, and 1312 is scheduled.

const lotDialog = (page: Page) => page.getByRole('dialog').first()
const logDialog = (page: Page) => page.getByRole('dialog', { name: 'Bid log' })
const history = (page: Page) => lotDialog(page).getByRole('region', { name: 'Bid history' })
const rows = (page: Page) => history(page).getByRole('listitem')
const form = (page: Page) => lotDialog(page).getByRole('textbox', { name: /maximum/ })
const code = /^\d+-[0-9a-f]{12}$/
const time = /^[A-Z][a-z]{2} \d+, \d+:\d\d [AP]M E[SD]T$/

test.use({ timezoneId: 'America/New_York' })

/** Runs Python with the app's code on the tests' own database. */
function python(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  python(
    'import os, psycopg, sys\n' +
      `psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(${JSON.stringify(statement)})`,
  )
}

/** Runs `body` with `db`, a session whose work is committed at the end, and `lot(number)`. */
function withDb(body: string) {
  python(`
import asyncio
from uuid import uuid4
from sqlalchemy import select
from app.auctions import bidding, opening
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)

    async def lot(number):
        async with sessions() as db:
            return await db.scalar(
                select(Auction.id).join(Listing, Listing.id == Auction.listing_id)
                .where(Listing.lot_number == number)
            )

    async def user(email):
        async with sessions() as db:
            return await db.scalar(select(User.id).where(User.email == email))

${body.replace(/^/gm, '    ')}
    await engine.dispose()

asyncio.run(main())
`)
}

/** Opens the scheduled lot 1312 now, so it is live with no bids. */
function openWithNoBids() {
  sql(
    'UPDATE auctions SET starts_at = now() - interval $$1 minute$$, ends_at = now() + interval $$5 days$$ ' +
      'WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1312)',
  )
  withDb(`
async with sessions.begin() as db:
    await opening.open(db, await lot(1312))
`)
}

/** Opens lot 1312 and places `count` bids on it, $100 apart from $1,000, by Priya and Maximiliana. */
function openWithBids(count: number) {
  openWithNoBids()
  withDb(`
auction = await lot(1312)
people = [await user("priya@example.com"), await user("maximiliana.f@example.com")]
for place in range(${count}):
    async with sessions.begin() as db:
        await bidding.place(db, auction, people[place % 2], 1000_00 + place * 100_00, uuid4())
`)
}

/** Theo raises his maximum on lot 1308 to $140,000, from a browser of his own. */
function theoBids() {
  withDb(`
async with sessions.begin() as db:
    await bidding.place(db, await lot(1308), await user("theo@example.com"), 140_000_00, uuid4())
`)
}

/** Moves lot 1308's end to a few seconds from now. */
function endSoon(seconds: number) {
  sql(
    `UPDATE auctions SET ends_at = now() + interval '${seconds} seconds'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1308`,
  )
}

/** What the worker's loop does each quarter second, until lot 1308 has closed. */
function closeWhenDue() {
  python(`
import asyncio
from sqlalchemy import select
from app.auctions import closing
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    for _ in range(80):
        await closing.close_due(sessions)
        async with sessions() as db:
            status = await db.scalar(
                select(Auction.status).join(Listing, Listing.id == Auction.listing_id)
                .where(Listing.lot_number == 1308)
            )
        if status != "live":
            break
        await asyncio.sleep(0.25)
    await engine.dispose()

asyncio.run(main())
`)
}

/** What an admin's removal does to a lot (STR-48), as bid-log.spec.ts does it. */
function cancel(lot: number) {
  withDb(`
from app.auctions.clock import db_now, in_ms
from app.log import entries
async with sessions.begin() as db:
    auction = await db.scalar(select(Auction).where(Auction.id == await lot(${lot})).with_for_update())
    auction.status = "cancelled"
    await entries.add(db, auction.id, "cancelled", {
        "time": in_ms(await db_now(db)), "reason": "The maker could not be confirmed.",
    })
`)
}

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function pageFor(browser: Browser, baseURL: string, email: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  await signIn(context, baseURL, email)
  return context.newPage()
}

/** Priya bids `maximum` on lot 1308 in `page`, and closes the receipt. */
async function bid(page: Page, maximum: string) {
  await page.getByRole('textbox', { name: /maximum/ }).fill(maximum)
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(page.getByRole('dialog', { name: 'Bid accepted' })).toBeVisible()
}

/** Each row's bid number, newest first. */
async function numbers(page: Page) {
  const texts = await rows(page).allTextContents()
  return texts.map((text) => Number(/Bid (\d+)/.exec(text)?.[1]))
}

/** True when `first` comes before `second` in the page's markup. */
async function inOrder(first: Locator, second: Locator) {
  const other = await second.elementHandle()
  return first.evaluate(
    (element, after) => Boolean(element.compareDocumentPosition(after!) & Node.DOCUMENT_POSITION_FOLLOWING),
    other,
  )
}

const top = async (part: Locator) => (await part.boundingBox())!.y

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a live lot shows its four newest bids, newest first, each sealed with its code and time', async ({
  page,
}) => {
  await open(page, '/lots/1308')
  await expect(history(page).getByRole('heading', { name: 'Bid history' })).toBeVisible()
  await expect(rows(page)).toHaveCount(4)
  expect(await numbers(page)).toEqual([47, 46, 45, 44])
  for (const [index, row] of (await rows(page).all()).entries()) {
    await expect(row).toContainText(`Bid ${47 - index}`)
    await expect(row).toContainText(/Bidder \d+/)
    await expect(row).toContainText('Sealed')
    await expect(row.getByText(code)).toHaveText(new RegExp(`^${47 - index}-`))
    await expect(row.locator('time')).toHaveText(time)
  }
  await checkScreens(page)
})

test('show earlier bids brings the other two, and then the button goes', async ({ page }) => {
  openWithBids(6)
  await open(page, '/lots/1312')
  expect(await numbers(page)).toEqual([6, 5, 4, 3])
  const earlier = history(page).getByRole('button', { name: 'Show earlier bids' })
  await earlier.click()
  await expect(rows(page)).toHaveCount(6)
  expect(await numbers(page)).toEqual([6, 5, 4, 3, 2, 1])
  await expect(earlier).toHaveCount(0)
  await expect(history(page)).not.toContainText('Opened')

  // A long history loads four at a time.
  await open(page, '/lots/1308')
  await history(page).getByRole('button', { name: 'Show earlier bids' }).click()
  await expect(rows(page)).toHaveCount(8)
  expect(await numbers(page)).toEqual([47, 46, 45, 44, 43, 42, 41, 40])
})

test('view bid log opens the full log, where save log is', async ({ page }) => {
  await open(page, '/lots/1308')
  await history(page).getByRole('button', { name: 'View bid log' }).click()
  await expect(logDialog(page)).toBeVisible()
  await expect(logDialog(page)).toContainText('Lot 1308 · Live · newest first')
  await expect(logDialog(page).getByRole('button', { name: 'Save log' })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(logDialog(page)).toHaveCount(0)
  await expect(history(page)).toBeVisible()
})

test('another bid shows at the top within a second', async ({ page, browser, baseURL }) => {
  await open(page, '/lots/1308')
  await expect(rows(page).first()).toContainText('Bid 47')
  const priya = await pageFor(browser, baseURL!, 'priya@example.com')
  await open(priya, '/lots/1308')
  await bid(priya, '$131,000')
  await expect(rows(page).first()).toContainText('Bid 48', { timeout: 1000 })
  await expect(rows(page)).toHaveCount(4)
  await expect(rows(page).nth(1)).toContainText('Bid 47')
  await priya.context().close()
})

test('a lot with an extension lists only its bids', async ({ page, browser, baseURL }) => {
  // Under two minutes left, so Priya's bid moves the end and the log records it.
  endSoon(90)
  const priya = await pageFor(browser, baseURL!, 'priya@example.com')
  await open(priya, '/lots/1308')
  await bid(priya, '$131,000')
  await priya.context().close()
  await open(page, '/lots/1308')
  expect(await numbers(page)).toEqual([48, 47, 46, 45])
  await expect(history(page)).not.toContainText('Extended')
})

test('at the close the list shows each revealed maximum', async ({ page }) => {
  endSoon(4)
  await open(page, '/lots/1308')
  await expect(rows(page).first()).toContainText('Sealed')
  closeWhenDue()
  await expect(lotDialog(page)).toContainText('Sold', { timeout: 10_000 })
  await expect(history(page).getByText('Sealed')).toHaveCount(0)
  for (const row of await rows(page).all()) await expect(row).toContainText(/\$[\d,]+ maximum/)
  // Theo's $129,000 is the leader's maximum, bid 47's.
  await expect(rows(page).first()).toContainText('$129,000 maximum')
})

test('a sold lot, as its winner sees it, shows the revealed maximums', async ({ context, page, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1254')
  await expect(lotDialog(page)).toContainText('You won')
  expect(await numbers(page)).toEqual([9, 8, 7, 6])
  await expect(rows(page).first()).toContainText('Bidder 4')
  await expect(rows(page).first()).toContainText('$790 maximum')
  await expect(rows(page).nth(1)).toContainText('$770 maximum')
  await expect(history(page).getByRole('button', { name: 'Show earlier bids' })).toBeVisible()
  await checkScreens(page)
})

test('a scheduled or live lot with no bids says "No bids yet."', async ({ page }) => {
  sql("UPDATE auctions SET starts_at = '2099-12-21T00:05Z', ends_at = '2099-12-24T00:05Z' WHERE status = 'scheduled'")
  await open(page, '/lots/1312')
  await expect(history(page)).toContainText('No bids yet.')
  await expect(rows(page)).toHaveCount(0)
  await checkScreens(page)
  openWithNoBids()
  await open(page, '/lots/1312')
  await expect(lotDialog(page)).toContainText('Live')
  await expect(history(page)).toContainText('No bids yet.')
  await expect(rows(page)).toHaveCount(0)
  await expect(history(page).getByRole('button', { name: 'Show earlier bids' })).toHaveCount(0)
})

test('an unsold lot says "No bids."', async ({ page }) => {
  await open(page, '/lots/1249')
  await expect(lotDialog(page)).toContainText('Unsold')
  await expect(history(page)).toContainText('No bids.')
  await expect(history(page)).not.toContainText('No bids yet.')
  await expect(rows(page)).toHaveCount(0)
})

test("the history's API answer on a live lot has no maximum or salt", async ({ page, request }) => {
  await open(page, '/lots/1308')
  const lot = await (await request.get('/api/lots/1308')).json()
  const response = await request.get(`/api/auctions/${lot.auction_id}/log?only=bids`)
  expect(response.status()).toBe(200)
  const text = await response.text()
  expect(text).not.toMatch(/maximum|salt/i)
  const answer = JSON.parse(text)
  expect(answer.entries.map((entry: { kind: string }) => entry.kind)).toEqual(['bid', 'bid', 'bid', 'bid'])
})

test('the history sits after the countdown and before the increment and the form, at every width', async ({
  context,
  page,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await open(page, '/lots/1308')
    const lot = lotDialog(page)
    const countdown = lot.getByText('Ends in')
    const increment = lot.getByText('Bids rise by $500.')
    expect(await inOrder(countdown, history(page)), `${width}`).toBe(true)
    expect(await inOrder(history(page), increment), `${width}`).toBe(true)
    expect(await inOrder(increment, form(page)), `${width}`).toBe(true)
    // Drawn in the same order, the photo and the description outside it.
    expect(await top(countdown)).toBeLessThan(await top(history(page)))
    expect(await top(history(page))).toBeLessThan(await top(increment))
    expect(await top(increment)).toBeLessThan(await top(form(page)))
  }
  const description = lotDialog(page).getByText('G50 five-speed')
  expect(await top(lotDialog(page).getByRole('img').first())).toBeLessThan(await top(history(page)))
  expect(await top(form(page))).toBeLessThan(await top(description))
})

test('with a long history on a short window the dialog stays within 90% and scrolls inside', async ({
  page,
}) => {
  for (const [width, height] of [
    [1280, 600],
    [390, 640],
  ]) {
    await page.setViewportSize({ width, height })
    await open(page, '/lots/1308')
    await history(page).getByRole('button', { name: 'Show earlier bids' }).click()
    await expect(rows(page)).toHaveCount(8)
    const box = (await lotDialog(page).boundingBox())!
    expect(box.height, `${width}`).toBeLessThanOrEqual(height * 0.9 + 1)
    const content = lotDialog(page).locator(':scope > div').last()
    const { inside, shown } = await content.evaluate((element) => ({
      inside: element.scrollHeight,
      shown: element.clientHeight,
    }))
    expect(inside, `${width}`).toBeGreaterThan(shown)
    await rows(page).last().scrollIntoViewIfNeeded()
    await expect(rows(page).last()).toBeInViewport()
    await expect(lotDialog(page).getByRole('button', { name: 'Close' })).toBeInViewport()
  }
})

test('the history stays after bidding, as the leader and then outbid', async ({ context, page, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await bid(page, '$131,000')
  await page.getByRole('dialog', { name: 'Bid accepted' }).getByRole('button', { name: 'View lot' }).click()
  await expect(lotDialog(page)).toContainText("You're winning")
  await expect(rows(page).first()).toContainText('Bid 48')
  await expect(rows(page)).toHaveCount(4)
  await checkScreens(page)

  theoBids()
  await expect(lotDialog(page)).toContainText("You've been outbid")
  await expect(rows(page).first()).toContainText('Bid 49', { timeout: 1000 })
  await expect(rows(page)).toHaveCount(4)
  await page.reload()
  await expect(lotDialog(page)).toContainText("You've been outbid")
  await expect(rows(page)).toHaveCount(4)
  expect(await numbers(page)).toEqual([49, 48, 47, 46])
  await checkScreens(page)
})

test('a cancelled lot keeps its log in place of the history', async ({ page }) => {
  cancel(1268)
  await open(page, '/lots/1268')
  await expect(history(page)).toHaveCount(0)
  const log = lotDialog(page).getByRole('list', { name: 'Bid log' })
  await expect(log.getByRole('listitem').first()).toContainText('Cancelled')
  await expect(log.getByRole('listitem').nth(1)).toContainText('Bid 19')
  await expect(lotDialog(page)).toContainText('Showing the last 2 of 21 entries.')
})
