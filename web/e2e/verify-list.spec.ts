import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-72: Verify a bid lists closed auctions (REQ-25), with BUG-249 and BUG-250. The sample data's
// Technics sale (lot 1254) closed a day ago at $780, after the unsold paper lamp (lot 1249). Lot
// 1291, the Eames chair, is live; lot 1308, the Porsche, is live with 47 bids.
const technics = 'Technics SL-1200 MK2'
const lamp = 'Paper table lamp, 1970s'
const porsche = '1989 Porsche 911 Turbo'
const root = new URL('../../', import.meta.url).pathname
const shots = new URL('../../.pod/screenshots/STR-72/', import.meta.url).pathname

test.use({ timezoneId: 'America/New_York' })

/** Runs Python with the app's code on the tests' own database, and gives what it prints. */
function python(code: string) {
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code], {
    encoding: 'utf8',
  }).trim()
}

const session = `
import asyncio
from datetime import timedelta
from sqlalchemy import select
from app.auctions.clock import db_now, in_ms
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Bid, Listing, ListingPhoto
from app.log import entries
from app.settings import get_settings
`

/** Cancels lot 1291 as an admin's removal would: the row locked, the status, the close and the
 * entry. */
function cancelChair() {
  python(`${session}
async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        auction = await db.scalar(
            select(Auction).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == 1291).with_for_update()
        )
        now = await db_now(db)
        auction.status = "cancelled"
        auction.closed_at = now
        await db.flush()
        await entries.add(db, auction.id, "cancelled", {"time": in_ms(now), "reason": "Not as described."})
    await engine.dispose()

asyncio.run(main())
`)
}

/** Adds `count` unsold lots, closed before the sample's two, with the lamp's photo. */
function addClosed(count: number) {
  python(`${session}
async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        lamp = await db.scalar(select(Listing).where(Listing.lot_number == 1249))
        photo = await db.scalar(select(ListingPhoto).where(ListingPhoto.listing_id == lamp.id).order_by(ListingPhoto.position).limit(1))
        now = await db_now(db)
        for place in range(${count}):
            listing = Listing(
                seller_id=lamp.seller_id, lot_number=4000 + place, title=f"Closed lot {place + 1}",
                description=lamp.description, category=lamp.category, location=lamp.location,
                starting_price_cents=lamp.starting_price_cents, length_days=3, status="published",
                published_at=now - timedelta(days=30),
            )
            db.add(listing)
            await db.flush()
            db.add(ListingPhoto(
                listing_id=listing.id, position=1, upload_key=f"uploads/closed-{place}",
                small_key=photo.small_key, medium_key=photo.medium_key, large_key=photo.large_key,
                checked_at=now,
            ))
            ends = now - timedelta(days=10, hours=place)
            db.add(Auction(
                listing_id=listing.id, status="unsold", starts_at=ends - timedelta(days=3),
                ends_at=ends, current_price_cents=lamp.starting_price_cents, closed_at=ends,
            ))
    await engine.dispose()

asyncio.run(main())
`)
}

/** The receipt code of bid `bid` on lot `lot`, from the database. */
function codeOf(lot: number, bid: number) {
  return python(`${session}
async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        print(await db.scalar(
            select(Bid.receipt_code).join(Auction, Auction.id == Bid.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == ${lot}, Bid.sequence == ${bid})
        ))
    await engine.dispose()

asyncio.run(main())
`)
}

const list = (page: Page) => page.getByRole('list', { name: 'Closed auctions' })
const rows = (page: Page) => list(page).getByRole('listitem')
const row = (page: Page, title: string) => rows(page).filter({ hasText: title })
const result = (page: Page) => page.getByRole('dialog', { name: /Result verified|Check failed/ })
const checks = (dialog: Locator) => dialog.getByRole('list', { name: 'Checks' }).getByRole('listitem')
const found = (page: Page) => page.getByRole('dialog', { name: 'Receipt found' })
const field = (page: Page) => page.getByRole('textbox', { name: 'Receipt code' })

async function openVerify(page: Page, address = '/verify') {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

/** Selects a closed auction in the list, and gives its result once the checks have run. */
async function select(page: Page, title: string) {
  await row(page, title).getByRole('button', { name: title }).click()
  await expect(result(page)).toBeVisible()
  return result(page)
}

async function enter(page: Page, code: string) {
  await field(page).fill(code)
  await page.getByRole('button', { name: 'Check receipt' }).click()
}

async function checkScreens(page: Page, name: string) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      await checkScreen(page)
      if (colorScheme === 'light') {
        await page.screenshot({
          path: `${shots}after-${name}-${width === 1280 ? 'desktop' : 'phone'}.png`,
          fullPage: true,
        })
      }
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 900 })
}

/** Whether `first` comes before `second` in the page. */
async function before(first: Locator, second: Locator) {
  const other = await second.elementHandle()
  return first.evaluate(
    (node, next) => !!next && !!(node.compareDocumentPosition(next) & Node.DOCUMENT_POSITION_FOLLOWING),
    other,
  )
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a visitor sees closed auctions below the code field, newest closed first', async ({ page }) => {
  await openVerify(page)
  await expect(page.getByRole('heading', { name: 'Or check a closed auction' })).toBeVisible()
  await expect(page.getByText('Most recently closed first. Select one to run its checks.')).toBeVisible()
  await expect(rows(page)).toHaveCount(2)
  await expect(rows(page).nth(0)).toContainText(technics)
  await expect(rows(page).nth(1)).toContainText(lamp)
  await expect(row(page, technics)).toContainText(/Lot 1254 · \$780 · closed \w{3} \d+, \d+:\d\d [AP]M E[SD]T/)
  await expect(row(page, lamp)).toContainText(/Lot 1249 · Unsold · closed \w{3} \d+, \d+:\d\d [AP]M E[SD]T/)
  for (const title of [technics, lamp]) {
    await expect(row(page, title).getByRole('img', { name: `Photo of ${title}` })).toBeVisible()
  }
  expect(await before(field(page), list(page))).toBe(true)
  // One page needs no pager.
  await expect(page.getByRole('navigation', { name: 'Pages' })).toHaveCount(0)
  await checkScreens(page, 'verify-visitor')
})

test('a signed-in bidder sees them below the saved receipts', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openVerify(page)
  const saved = page.getByRole('list', { name: 'Your receipts' })
  await expect(saved).toBeVisible()
  await expect(rows(page).nth(0)).toContainText(technics)
  expect(await before(saved, list(page))).toBe(true)
  await checkScreens(page, 'verify-bidder')
})

test('selecting the Technics runs its checks: nine matching bids, $790, $770 and $780', async ({ page }) => {
  await openVerify(page)
  const dialog = await select(page, technics)
  await expect(dialog).toHaveAccessibleName('Result verified')
  await expect(dialog).toContainText(`${technics} · Lot 1254`)
  await expect(dialog).toContainText(/Winner\s*Bidder 4/)
  await expect(dialog).toContainText(/Final price\s*\$780/)
  await expect(dialog).toContainText(/Winning maximum\s*\$790/)
  await expect(dialog).toContainText(/Runner-up’s maximum\s*\$770/)
  await expect(checks(dialog)).toHaveCount(5)
  await expect(checks(dialog).filter({ hasText: 'All 9 maximums match their seals' })).toContainText('Pass')
  await expect(dialog).not.toContainText('Fail')
  // It opened on this page.
  await expect(page).toHaveURL(/\/verify$/)
  await checkScreens(page, 'verify-technics')
  await dialog.getByRole('button', { name: 'Close' }).click()
  await expect(result(page)).toHaveCount(0)
  await expect(field(page)).toBeVisible()
})

test('selecting an Unsold auction says there is no winner or price, with its two checks', async ({ page }) => {
  await openVerify(page)
  const dialog = await select(page, lamp)
  await expect(dialog).toHaveAccessibleName('Result verified')
  await expect(dialog).toContainText(`${lamp} · Lot 1249 · Unsold`)
  await expect(dialog).toContainText('No bids, so there is no winner or price.')
  await expect(checks(dialog)).toHaveCount(2)
  await expect(checks(dialog).nth(0)).toContainText('Entries are unbroken and in order')
  await expect(checks(dialog).nth(1)).toContainText('The rules give no winner')
  for (const place of [0, 1]) await expect(checks(dialog).nth(place)).toContainText('Pass')
  // Its log's entries are listed, as v-unsold-result draws them.
  const log = dialog.getByRole('list', { name: 'Bid log' })
  await expect(log.getByRole('listitem')).toHaveCount(2)
  await expect(log.getByRole('listitem').first()).toContainText('Closed')
  await expect(log.getByRole('listitem').last()).toContainText('Opened')
  await checkScreens(page, 'verify-unsold')
})

test('a cancelled auction is not listed', async ({ page }) => {
  cancelChair()
  await openVerify(page)
  await expect(rows(page)).toHaveCount(2)
  await expect(list(page)).not.toContainText('Eames')
})

test('30 closed auctions show 24, then 6 on the next page', async ({ page }) => {
  addClosed(28)
  await openVerify(page)
  await expect(rows(page)).toHaveCount(24)
  await expect(rows(page).nth(0)).toContainText(technics)
  await expect(rows(page).nth(2)).toContainText('Closed lot 1')
  const pager = page.getByRole('navigation', { name: 'Pages' })
  await expect(pager).toContainText('Page 1 of 2')
  await pager.getByRole('link', { name: 'Next' }).click()
  await expect(pager).toContainText('Page 2 of 2')
  await expect(rows(page)).toHaveCount(6)
  await expect(rows(page).nth(0)).toContainText('Closed lot 23')
  await expect(rows(page).nth(5)).toContainText('Closed lot 28')
  await expect(field(page)).toBeVisible()
  await checkScreens(page, 'verify-page-2')
  await pager.getByRole('link', { name: 'Previous' }).click()
  await expect(rows(page)).toHaveCount(24)
})

test('BUG-249: Check receipt from the catalog’s lot dialog leaves no lot dialog over Verify a bid', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openVerify(page, '/')
  await page.getByRole('article').filter({ hasText: porsche }).getByRole('link').first().click()
  const lot = page.getByRole('dialog', { name: porsche })
  await expect(lot).toBeVisible()
  await lot.getByRole('textbox', { name: /maximum/ }).fill('131000')
  await lot.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('button', { name: 'Confirm bid' }).click()
  const receipt = page.getByRole('dialog', { name: 'Bid accepted' })
  await expect(receipt).toBeVisible()

  await receipt.getByRole('link', { name: 'Check receipt' }).click()

  await expect(page).toHaveURL(/\/verify\?code=/)
  await expect(found(page)).toBeVisible()
  await expect(page.getByRole('dialog', { name: porsche })).toHaveCount(0)
  await expect(page.getByRole('dialog', { name: 'Bid accepted' })).toHaveCount(0)
  await found(page).getByRole('button', { name: 'Close' }).click()
  await expect(page.getByRole('dialog')).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'Verify a bid' })).toBeVisible()
  await expect(field(page)).toBeVisible()
  await expect(page).toHaveURL(/\/verify/)
})

test('BUG-250: a receipt on a tampered log shows Check failed and no won or lost sentence', async ({ page }) => {
  const sixth = codeOf(1254, 6)
  const fourth = codeOf(1254, 4)
  execFileSync('bin/tamper', ['1254', 'maximum', '6', '460'], { cwd: root })
  await openVerify(page)
  await enter(page, sixth)
  let dialog = found(page)
  await expect(checks(dialog).filter({ hasText: 'Maximum matches its seal' })).toContainText('Fail')
  await expect(dialog).toContainText('Check failed')
  await expect(dialog).toContainText('The log and the recorded result disagree.')
  await expect(dialog).not.toContainText(/This bid (won|did not win)/)
  await checkScreens(page, 'tampered-maximum')
  await dialog.getByRole('button', { name: 'Close' }).click()

  // With bid 5 removed, bid 4's own entry and seal still match, but the log no longer holds.
  execFileSync('bin/tamper', ['1254', 'remove', '5'], { cwd: root })
  await enter(page, fourth)
  dialog = found(page)
  await expect(checks(dialog).filter({ hasText: 'Fingerprint matches the log' })).toContainText('Pass')
  await expect(checks(dialog).filter({ hasText: 'Maximum matches its seal' })).toContainText('Pass')
  await expect(dialog).toContainText('Check failed')
  await expect(dialog).not.toContainText(/This bid (won|did not win)/)
  await checkScreens(page, 'tampered-removed')
})

test('BUG-250: a receipt on a clean log shows no Check failed', async ({ page }) => {
  await openVerify(page)
  await enter(page, codeOf(1254, 9))
  const dialog = found(page)
  await expect(dialog).toContainText('This bid won at $780.')
  await expect(dialog).not.toContainText('Check failed')
})
