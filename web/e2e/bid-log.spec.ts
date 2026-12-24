import { execFileSync } from 'node:child_process'
import { readFile } from 'node:fs/promises'
import { expect, type Page, test } from '@playwright/test'
import { body, fingerprint, receiptCode } from '../lib/verify/fingerprints.ts'
import type { LogEntry } from '../lib/verify/types.ts'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData } from './support/session.ts'

const failed = "That didn't go through. Try again."
// The sample accounts that sell and bid on lot 1308 and the others.
const people = ['Stuttgart Garage', 'Theo Lindqvist', 'Maximiliana Featherstonehaugh', 'Priya Raman']
const emails = ['garage@example.com', 'theo@example.com', 'maximiliana.f@example.com', 'priya@example.com']

const lotDialog = (page: Page) => page.getByRole('dialog').first()
const logDialog = (page: Page) => page.getByRole('dialog', { name: 'Bid log' })
const entries = (page: Page) => logDialog(page).getByRole('listitem')

// The sample lots' times are written for a reader in New York.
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

/** What an admin's removal does to a lot (STR-48): the row locked, cancelled and logged at once. */
function cancel(lot: number) {
  python(`
import asyncio
from sqlalchemy import select
from app.auctions.clock import db_now, in_ms
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.log import entries
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        auction = await db.scalar(
            select(Auction).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == ${lot}).with_for_update()
        )
        auction.status = "cancelled"
        await entries.add(db, auction.id, "cancelled", {
            "time": in_ms(await db_now(db)), "reason": "The maker could not be confirmed.",
        })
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
  python(`
import asyncio
from sqlalchemy import select
from app.auctions import opening
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        auction_id = await db.scalar(
            select(Auction.id).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == 1312)
        )
        await opening.open(db, auction_id)
    await engine.dispose()

asyncio.run(main())
`)
}

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function openLog(page: Page, lot: number, bids: string) {
  await open(page, `/lots/${lot}`)
  await lotDialog(page).getByRole('button', { name: bids }).click()
  await expect(logDialog(page)).toBeVisible()
}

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

async function showAll(page: Page) {
  const earlier = logDialog(page).getByRole('button', { name: 'Show earlier bids' })
  while (await earlier.isVisible()) {
    const before = await entries(page).count()
    await earlier.click()
    await expect(entries(page)).not.toHaveCount(before)
  }
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a visitor opens the log of lot 1308, newest first with every maximum sealed', async ({
  page,
}) => {
  await openLog(page, 1308, '47 bids')
  await expect(logDialog(page)).toContainText('Lot 1308 · Live · newest first')
  const first = entries(page).first()
  await expect(first).toContainText('Bid 47')
  await expect(first).toContainText(/Bidder \d+/)
  await expect(first).toContainText('Sealed')
  await expect(first.locator('time')).toHaveText(/^[A-Z][a-z]{2} \d+, \d+:\d\d [AP]M E[SD]T$/)
  await expect(first).toContainText(/47-[0-9a-f]{12}/)
  const shown = await entries(page).count()
  expect(shown).toBeGreaterThan(1)
  await expect(logDialog(page).getByText('Sealed')).toHaveCount(shown)
  await expect(logDialog(page)).toContainText(`Showing bids 47 to ${48 - shown} of 47.`)
  await expect(logDialog(page)).toContainText('Maximums are revealed after the close.')
  await checkScreens(page)

  // The code and the time keep their sides in every entry (BUG-4).
  for (const entry of await entries(page).all()) {
    const code = (await entry.getByText(/^\d+-[0-9a-f]{12}$/).boundingBox())!
    const time = (await entry.locator('time').boundingBox())!
    expect(code.x).toBeLessThan(time.x)
  }

  await page.keyboard.press('Escape')
  await expect(logDialog(page)).toHaveCount(0)
  await expect(lotDialog(page)).toContainText('1989 Porsche 911 Turbo')
})

test('show earlier bids to the end gives every bid once, then the opened entry', async ({
  page,
}) => {
  await openLog(page, 1308, '47 bids')
  await showAll(page)
  const texts = await entries(page).allTextContents()
  expect(texts).toHaveLength(48)
  const numbers = texts.slice(0, 47).map((text) => Number(/Bid (\d+)/.exec(text)?.[1]))
  expect(numbers).toEqual(Array.from({ length: 47 }, (_, index) => 47 - index))
  expect(texts[47]).toContain('Opened')
  expect(texts[47]).toContain('Seller')
  await expect(logDialog(page)).toContainText('Showing bids 47 to 1 of 47.')
})

test('save log on a live lot downloads the pinned JSON with no maximum or salt', async ({
  page,
}) => {
  await openLog(page, 1308, '47 bids')
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    logDialog(page).getByRole('button', { name: 'Save log' }).click(),
  ])
  expect(download.suggestedFilename()).toBe('lotline-1308.json')
  const text = await readFile((await download.path())!, 'utf8')
  const saved = JSON.parse(text)

  expect(Object.keys(saved).sort()).toEqual(
    ['entries', 'lot', 'price', 'public_copy_url', 'saved_at', 'start', 'status', 'title', 'winner'].sort(),
  )
  // While live, `price` is the price the lot shows (REQ-20 AC2): $128,500 after 47 bids.
  expect(saved).toMatchObject({ lot: 1308, status: 'live', winner: null, price: 128_500_00 })
  const log: LogEntry[] = saved.entries
  expect(log).toHaveLength(48)
  let previous = '0'.repeat(64)
  for (const [index, entry] of log.entries()) {
    expect(Object.keys(entry).sort()).toEqual(['code', 'data', 'hash', 'kind', 'lot', 'previous', 'seq'])
    expect(entry.lot).toBe(1308)
    expect(entry.seq).toBe(index + 1)
    expect(entry.previous).toBe(previous)
    expect(await fingerprint(previous, body(entry))).toBe(entry.hash)
    expect(entry.code).toBe(entry.kind === 'bid' ? receiptCode(entry.data.bid as number, entry.hash) : null)
    previous = entry.hash
  }
  expect(saved.start).toBe(log[0].data.start)
  expect(log[0].kind).toBe('opened')
  for (const entry of log.slice(1)) {
    expect(entry.kind).toBe('bid')
    expect(Object.keys(entry.data).sort()).toEqual(['bid', 'bidder', 'seal', 'time'])
  }
  expect(text).not.toMatch(/maximum|salt/i)

  // Each bid's code in the log is the one the file gives.
  const last = log[47]
  await expect(entries(page).first()).toContainText(receiptCode(47, last.hash))
})

test("neither the API's answer nor the file names anybody", async ({ page }) => {
  await open(page, '/lots/1308')
  const [answer] = await Promise.all([
    page.waitForResponse((response) => /\/api\/auctions\/\d+\/log/.test(response.url())),
    lotDialog(page).getByRole('button', { name: '47 bids' }).click(),
  ])
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    logDialog(page).getByRole('button', { name: 'Save log' }).click(),
  ])
  for (const text of [await answer.text(), await readFile((await download.path())!, 'utf8')]) {
    for (const person of [...people, ...emails]) expect(text).not.toContain(person)
    expect(text).not.toMatch(/"(user_id|account|account_id|email|name|seller_id|seller_name)"/)
  }
  await expect(logDialog(page)).not.toContainText('Stuttgart Garage')
})

test('a lot with no bids has only its opened entry', async ({ page }) => {
  openWithNoBids()
  await openLog(page, 1312, '0 bids')
  await expect(entries(page)).toHaveCount(1)
  await expect(entries(page).first()).toContainText('Opened')
  await expect(entries(page).first()).toContainText('$900 start')
  await expect(logDialog(page).getByRole('button', { name: 'Show earlier bids' })).toHaveCount(0)
})

test('a cancelled lot shows the end of its log, with every maximum still sealed', async ({
  page,
}) => {
  cancel(1268)
  await open(page, '/lots/1268')
  const log = lotDialog(page).getByRole('list', { name: 'Bid log' })
  await expect(lotDialog(page)).toContainText('Cancelled')
  const first = log.getByRole('listitem').first()
  await expect(first).toContainText('Cancelled')
  await expect(first).toContainText('The maker could not be confirmed.')
  await expect(log.getByRole('listitem').nth(1)).toContainText('Bid 19')
  await expect(log.getByRole('listitem').nth(1)).toContainText('Sealed')
  await expect(lotDialog(page)).toContainText('Showing the last 2 of 21 entries.')
  await checkScreens(page)

  const earlier = lotDialog(page).getByRole('button', { name: 'Show earlier entries' })
  while (await earlier.isVisible()) {
    const before = await log.getByRole('listitem').count()
    await earlier.click()
    await expect(log.getByRole('listitem')).not.toHaveCount(before)
  }
  await expect(log.getByRole('listitem')).toHaveCount(21)
  await expect(log.getByText('Sealed')).toHaveCount(19)
  await expect(log.getByRole('listitem').last()).toContainText('Opened')

  const [download] = await Promise.all([
    page.waitForEvent('download'),
    lotDialog(page).getByRole('button', { name: 'Save log' }).click(),
  ])
  const saved = JSON.parse(await readFile((await download.path())!, 'utf8'))
  expect(saved.status).toBe('cancelled')
  expect(saved.entries.at(-1).kind).toBe('cancelled')
  expect(JSON.stringify(saved)).not.toMatch(/maximum|salt/i)
})

// A draft has no auction, so no log: api/tests/log/test_public_log.py checks one.
test('the log of an unknown auction is not found', async ({ request }) => {
  for (const path of ['/api/auctions/999999/log', '/api/auctions/999999/log/file']) {
    const response = await request.get(path)
    expect(response.status()).toBe(404)
    expect(await response.json()).toMatchObject({ code: 'log_not_found' })
  }
})

test('a log that fails to load shows the shared message and can be tried again', async ({
  page,
}) => {
  await open(page, '/lots/1308')
  await page.route(/\/api\/auctions\/\d+\/log/, (route) => route.abort())
  await lotDialog(page).getByRole('button', { name: '47 bids' }).click()
  await expect(logDialog(page)).toContainText(failed)
  await checkScreens(page)
  await page.unroute(/\/api\/auctions\/\d+\/log/)
  await logDialog(page).getByRole('button', { name: 'Try again' }).click()
  await expect(entries(page).first()).toContainText('Bid 47')
  await expect(logDialog(page)).not.toContainText(failed)
})
