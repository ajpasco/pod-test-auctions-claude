import { execFileSync } from 'node:child_process'
import { type Browser, expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-81: when the open lot turns Live, is cancelled or is removed, the panel shows what a reload
// shows (REQ-5 AC1). BUG-389 and BUG-168.
//
// Lot 1312, Theo's Masi bicycle, is scheduled with no bids and a $900 starting price. Lot 1309,
// Theo's Braun radio, is live with 12 bids.

const root = new URL('../../', import.meta.url).pathname
// What the live connection brings shows within a second (REQ-5 AC1).
const second = { timeout: 1000 }
const visitorMessage = 'Sign in to bid or watch. Lotline is invite-only.'
const removed = 'This auction was removed by an admin. No one won, and no payment is due.'

const lotDialog = (page: Page) => page.getByRole('dialog').first()
const review = (page: Page) => page.getByRole('dialog', { name: 'Review bid' })
const maximumField = (page: Page) => lotDialog(page).getByRole('textbox', { name: /maximum/i })

test.use({ timezoneId: 'America/New_York' })

/** Runs Python with the app's code on the tests' own database. */
function python(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

/** Runs `body` with `db`, and the auction and listing of `lot` as `auction_id` and `listing_id`. */
function withAuction(lot: number, body: string) {
  python(`
import asyncio
from sqlalchemy import select, text
from app.auctions import cancelling, opening
from app.admin import listings
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        auction_id, listing_id = (await db.execute(
            select(Auction.id, Listing.id).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == ${lot})
        )).one()
${body
  .split('\n')
  .map((line) => `        ${line}`)
  .join('\n')}
    await engine.dispose()

asyncio.run(main())
`)
}

/** Opens the scheduled lot 1312 now, as the worker does at its start, and tells open pages. */
function openBike() {
  withAuction(
    1312,
    [
      'await db.execute(text("UPDATE auctions SET starts_at = now() - interval \'1 minute\', "',
      '    "ends_at = now() + interval \'5 days\' WHERE id = :id"), {"id": auction_id})',
      'await db.commit()',
      'await opening.open(db, auction_id)',
      'await db.commit()',
    ].join('\n'),
  )
}

/**
 * Opens the lot and waits until the live connection has sent its state, so that a change made
 * after this reaches the page.
 */
async function openLot(page: Page, lot: number) {
  const followed = new Promise<void>((resolve) => {
    page.on('websocket', (socket) =>
      socket.on('framereceived', ({ payload }) => {
        try {
          if (JSON.parse(String(payload)).lot_number === lot) resolve()
        } catch {
          // Not a lot's state.
        }
      }),
    )
  })
  await page.goto(`/lots/${lot}`)
  await expect(lotDialog(page)).toBeVisible()
  await followed
}

async function visitor(browser: Browser, baseURL: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  return { context, page: await context.newPage() }
}

async function checkScreens(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await checkScreen(page)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a scheduled lot opens while a bidder and a visitor have it open: the form, and the sign-in', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1312)
  await expect(lotDialog(page)).toContainText('Bidding opens when the auction starts.')
  const guest = await visitor(browser, baseURL!)
  await openLot(guest.page, 1312)
  await expect(lotDialog(guest.page)).toContainText('Bidding opens when the auction starts.')

  openBike()
  const lot = lotDialog(page)
  await expect(lot.getByRole('textbox', { name: 'Your maximum', exact: true })).toHaveValue('$900', second)
  await expect(lot.getByRole('button', { name: 'Review bid' })).toBeVisible(second)
  await expect(lot).not.toContainText('Bidding opens when the auction starts.')
  await expect(lotDialog(guest.page)).toContainText(visitorMessage, second)
  await expect(lotDialog(guest.page).getByRole('link', { name: 'Sign in' })).toBeVisible()
  await expect(lotDialog(guest.page)).not.toContainText('Bidding opens when the auction starts.')

  // What a reload shows.
  await lot.getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toContainText('$900')
  await guest.context.close()
})

test('the seller cancels a lot with its review open: no form, and confirming leads back to the lot', async ({
  page,
  context,
  baseURL,
}) => {
  openBike()
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1312)
  await maximumField(page).fill('$950')
  await lotDialog(page).getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toBeVisible()

  withAuction(1312, 'await cancelling.cancel(db, auction_id)\nawait db.commit()')
  const lot = lotDialog(page)
  await expect(lot.getByText('This auction was cancelled.')).toBeVisible(second)
  await expect(maximumField(page)).toHaveCount(0)
  await expect(lot.getByRole('button', { name: 'Review bid' })).toHaveCount(0)

  await review(page).getByRole('button', { name: 'Confirm bid' }).click()
  const check = review(page)
  await expect(check.getByRole('alert')).toContainText('This auction was cancelled.')
  await expect(check.getByRole('button', { name: 'Confirm bid' })).toHaveCount(0)
  await check.getByRole('button', { name: 'Back to lot' }).click()
  await expect(review(page)).toHaveCount(0)
  await expect(lot.getByText('This auction was cancelled.')).toBeVisible()
  await expect(maximumField(page)).toHaveCount(0)
  await checkScreens(page)
})

test('an admin removes a lot a bidder has open: the removal, with no form', async ({
  page,
  context,
  baseURL,
}) => {
  execFileSync('bin/sample-admin', { cwd: root })
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1309)
  await expect(maximumField(page)).toBeVisible()

  withAuction(
    1309,
    [
      "admin_id = await db.scalar(select(User.id).where(User.email == 'admin@example.com'))",
      "await listings.remove(db, admin_id, listing_id, 'The maker could not be confirmed.')",
    ].join('\n'),
  )
  const lot = lotDialog(page)
  await expect(lot.getByText(removed)).toBeVisible(second)
  await expect(maximumField(page)).toHaveCount(0)
  await expect(lot.getByRole('button', { name: 'Review bid' })).toHaveCount(0)
  await checkScreens(page)
})
