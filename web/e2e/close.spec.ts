import { execFileSync } from 'node:child_process'
import { type Browser, expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// Lot 1308 has 47 bids and a price of $128,500. Its leader, Theo, is Bidder 1.
const porsche = '1989 Porsche 911 Turbo'
const technics = 'Technics SL-1200 MK2'
const lamp = 'Paper table lamp, 1970s'

const lotDialog = (page: Page, title: string) => page.getByRole('dialog', { name: title })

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

/** Moves lot 1308's end to a few seconds from now. */
function endSoon(seconds: number) {
  sql(
    `UPDATE auctions SET ends_at = now() + interval '${seconds} seconds'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1308`,
  )
}

/** What the worker's loop does each quarter second, until the lot has closed. */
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

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function pageFor(browser: Browser, baseURL: string, email: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  await signIn(context, baseURL, email)
  return context.newPage()
}

async function checkScreens(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 900 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('an open lot turns Sold with its result when it closes, without a reload', async ({
  page,
}) => {
  await open(page, '/lots/1308')
  const lot = lotDialog(page, porsche)
  await expect(lot).toContainText('Current bid')
  endSoon(2)
  closeWhenDue()

  await expect(lot.getByText('Sold', { exact: true })).toBeVisible({ timeout: 1000 })
  await expect(lot).toContainText('Winning price', { timeout: 2000 })
  await expect(lot).toContainText('$128,500')
  await expect(lot).toContainText('47 bids')
  await expect(lot).toContainText(/Winner\s*Bidder 1/)
  await expect(lot).toContainText(/Closed \w{3} \d+, \d+:\d\d [AP]M E[SD]T/)
  await expect(lot.getByRole('button', { name: 'Review bid' })).toHaveCount(0)
  await expect(lot).not.toContainText('Ends in')
  // Still the same page: nothing reloaded it.
  expect(await page.evaluate(() => performance.getEntriesByType('navigation').length)).toBe(1)
})

test('the winner sees “You won”, and the other bidders do not', async ({ browser, baseURL }) => {
  const priya = await pageFor(browser, baseURL!, 'priya@example.com')
  await open(priya, '/lots/1308')
  await priya.getByRole('textbox', { name: /maximum/ }).fill('$131,000')
  await priya.getByRole('button', { name: 'Review bid' }).click()
  await priya.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(priya.getByRole('dialog', { name: 'Bid accepted' })).toBeVisible()
  await open(priya, '/lots/1308')

  // The bidder Priya passed.
  const loser = await pageFor(browser, baseURL!, 'theo@example.com')
  await open(loser, '/lots/1308')
  endSoon(2)
  closeWhenDue()

  const won = lotDialog(priya, porsche)
  await expect(won.getByRole('status').filter({ hasText: 'You won' })).toBeVisible({ timeout: 2000 })
  await expect(won).toContainText('$129,500')
  await expect(won).toContainText('That’s you')
  const lost = lotDialog(loser, porsche)
  await expect(lost).toContainText('Winning price', { timeout: 2000 })
  await expect(lost).not.toContainText('You won')
  await expect(lost).not.toContainText('That’s you')
})

test('the Technics sale shows its winning price, its winner and when it closed', async ({ page }) => {
  await open(page, '/lots/1254')
  const lot = lotDialog(page, technics)
  await expect(lot.getByText('Sold', { exact: true })).toBeVisible()
  await expect(lot).toContainText('Lot 1254 · Music')
  await expect(lot).toContainText(/Winning price\s*\$780/)
  await expect(lot).toContainText('9 bids')
  await expect(lot).toContainText(/Winner\s*Bidder 4/)
  await expect(lot).toContainText(/Closed \w{3} \d+, \d+:\d\d [AP]M E[SD]T/)
  await expect(lot).not.toContainText('Sign in to bid')
  await checkScreens(page)
})

test('Priya won the Technics sale, and the lot tells her so', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1254')
  const lot = lotDialog(page, technics)
  await expect(lot.getByRole('status').filter({ hasText: 'You won' })).toBeVisible()
  await expect(lot).toContainText(/Winner\s*Bidder 4\s*That’s you/)
  await checkScreens(page)
})

test('the unsold lamp shows its starting price, its close, no winner and its log', async ({
  page,
}) => {
  await open(page, '/lots/1249')
  const lot = lotDialog(page, lamp)
  // The status tag, beside the lot's number. The log's closed entry says Unsold too (BUG-165).
  const labels = lot.getByText('Lot 1249 · Design', { exact: true }).locator('..')
  await expect(labels.getByText('Unsold', { exact: true })).toBeVisible()
  await expect(lot).toContainText(/Starting price\s*\$45/)
  await expect(lot).toContainText(/Closed\s*\w{3} \d+/)
  await expect(lot).toContainText('No bids, so there is no winner.')
  await expect(lot).not.toContainText('Winner')
  const log = lot.getByRole('list', { name: 'Bid log' })
  await expect(log.getByRole('listitem')).toHaveCount(2)
  await expect(log.getByRole('listitem').first()).toContainText('Closed')
  await expect(log.getByRole('listitem').last()).toContainText('Opened')
  await expect(log.getByRole('listitem').last()).toContainText('$45 start')
  await checkScreens(page)
})
