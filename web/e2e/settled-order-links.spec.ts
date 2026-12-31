import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-83, BUG-171: the winner's lot and My bids show Pay only while the order awaits payment.
// Once it is Paid or Unpaid both show View order, the emails' words, which opens the order
// (REQ-8 AC1, AC4, REQ-21 AC2; docs/mockup.html#b-won, #b-mybids, #m-paid, #m-unpaid).
// The sample Technics sale, lot 1254: Priya won it at $780 from Theo.

const technics = 'Technics SL-1200 MK2'
const shots = '../.pod/screenshots/STR-83'

test.use({ timezoneId: 'America/New_York' })

/** Runs Python on the tests' own database, and gives what it prints. */
function python(code: string, ...args: string[]) {
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, ...args], {
    encoding: 'utf8',
  }).trim()
}

/** Runs a query on the tests' own database, and gives the first value of its first row. */
function sql(statement: string) {
  return python(
    'import os, psycopg, sys\n' +
      'done = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
      'row = done.fetchone() if done.description else None\n' +
      "print(row[0] if row else '')",
    statement,
  )
}

type Status = 'awaiting_payment' | 'paid' | 'unpaid'

/** Sets the order of this lot to `status`. */
function setStatus(lot: number, status: Status) {
  const paidAt = status === 'paid' ? "'2026-12-20T00:30Z'" : 'NULL'
  sql(
    `UPDATE orders SET status = '${status}', paid_at = ${paidAt} FROM auctions, listings ` +
      'WHERE auctions.id = orders.auction_id AND listings.id = auctions.listing_id ' +
      `AND lot_number = ${lot}`,
  )
}

const orderOf = (lot: number) =>
  `/orders/${sql(
    'SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id' +
      ` JOIN listings ON listings.id = listing_id WHERE lot_number = ${lot}`,
  )}`

/** Two more lots of Theo's that Priya won, 9001 and 9002, each closed with its order. */
function addTwoWins() {
  python(`
import asyncio
from datetime import timedelta
from uuid import uuid4
from sqlalchemy import func, select, update
from app.auctions import bidding, closing, scheduling
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, ListingPhoto, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        theo = await db.scalar(select(User.id).where(User.email == "theo@example.com"))
        priya = await db.scalar(select(User.id).where(User.email == "priya@example.com"))
        photo = await db.scalar(
            select(ListingPhoto).join(Listing, Listing.id == ListingPhoto.listing_id)
            .where(Listing.lot_number == 1268).order_by(ListingPhoto.position).limit(1)
        )
        for number in (9001, 9002):
            listing = Listing(
                seller_id=theo, lot_number=number, title=f"Won copy {number}", description="A copy.",
                category="Cameras", location="Salem, OR", starting_price_cents=100_00, length_days=3,
                status="published", published_at=func.now(),
            )
            db.add(listing)
            await db.flush()
            db.add(ListingPhoto(
                listing_id=listing.id, position=1, upload_key=f"uploads/won-{number}", checked_at=func.now(),
                small_key=photo.small_key, medium_key=photo.medium_key, large_key=photo.large_key,
            ))
            auction = await scheduling.schedule(db, listing)
            await db.commit()
            await bidding.place(db, auction.id, priya, 150_00, uuid4())
            await db.commit()
            await db.execute(
                update(Auction).where(Auction.id == auction.id).values(ends_at=func.now() - timedelta(seconds=1))
            )
            await db.commit()
            await closing.close(db, auction.id)
            await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
}

const main = (page: Page) => page.getByRole('main')
const lotDialog = (page: Page) => page.getByRole('dialog', { name: technics })
const myBidsRow = (page: Page, title: string) =>
  main(page)
    .getByRole('listitem')
    .filter({ has: page.getByRole('link', { name: title, exact: true }) })

async function openLot(page: Page) {
  await page.goto('/lots/1254')
  await expect(lotDialog(page).getByText('You won', { exact: true })).toBeVisible()
}

async function openMyBids(page: Page) {
  await page.goto('/my-bids')
  await expect(myBidsRow(page, technics).getByText('Won', { exact: true })).toBeVisible()
}

/** Each width, in light and dark, with a screenshot of each width in light. */
async function checkScreens(page: Page, name: string) {
  for (const [width, label] of [
    [1280, 'desktop'],
    [390, 'phone'],
  ] as const) {
    await page.setViewportSize({ width, height: 900 })
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      await checkScreen(page)
    }
    await page.emulateMedia({ colorScheme: 'light' })
    await page.screenshot({ path: `${shots}/after-${name}-${label}.png` })
  }
  await page.setViewportSize({ width: 1280, height: 900 })
}

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  await signIn(context, baseURL!, 'priya@example.com')
})

test('while the order awaits payment, the lot shows Pay $780 and My bids shows Pay', async ({ page }) => {
  const address = orderOf(1254)
  await openLot(page)
  await expect(lotDialog(page).getByRole('link', { name: 'Pay $780' })).toHaveAttribute('href', address)
  await expect(lotDialog(page).getByRole('link', { name: 'View order' })).toHaveCount(0)
  await checkScreens(page, 'won-awaiting')

  await openMyBids(page)
  const row = myBidsRow(page, technics)
  await expect(row.getByRole('link', { name: 'Pay', exact: true })).toHaveAttribute('href', address)
  await expect(row.getByRole('link', { name: 'View order' })).toHaveCount(0)
  await checkScreens(page, 'mybids-awaiting')
})

for (const [status, opened] of [
  ['paid', 'You paid $780 on Dec 19, 7:30 PM EST.'],
  ['unpaid', 'This order can’t be paid now.'],
] as const) {
  test(`once the order is ${status}, both show View order, which opens it`, async ({ page }) => {
    setStatus(1254, status)
    const address = orderOf(1254)
    await openLot(page)
    const fromLot = lotDialog(page).getByRole('link', { name: 'View order' })
    await expect(fromLot).toHaveAttribute('href', address)
    await expect(lotDialog(page).getByRole('link', { name: /^Pay/ })).toHaveCount(0)
    await checkScreens(page, `won-${status}`)
    await fromLot.click()
    await expect(page).toHaveURL(address)
    await expect(main(page).getByRole('heading', { name: technics, level: 1 })).toBeVisible()
    await expect(main(page)).toContainText(opened)

    await openMyBids(page)
    const row = myBidsRow(page, technics)
    const fromMyBids = row.getByRole('link', { name: 'View order' })
    await expect(fromMyBids).toHaveAttribute('href', address)
    await expect(row.getByRole('link', { name: 'Pay', exact: true })).toHaveCount(0)
    await checkScreens(page, `mybids-${status}`)
    await fromMyBids.click()
    await expect(page).toHaveURL(address)
    await expect(main(page)).toContainText(opened)
  })
}

test('My bids with one won lot of each status shows Pay or View order by its own', async ({ page }) => {
  addTwoWins()
  setStatus(9001, 'paid')
  setStatus(9002, 'unpaid')
  await openMyBids(page)
  await expect(myBidsRow(page, 'Won copy 9001').getByText('Won', { exact: true })).toBeVisible()
  const expected = [
    [technics, 'Pay', 1254],
    ['Won copy 9001', 'View order', 9001],
    ['Won copy 9002', 'View order', 9002],
  ] as const
  for (const [title, link, lot] of expected) {
    const row = myBidsRow(page, title)
    await expect(row.getByRole('link', { name: link, exact: true })).toHaveAttribute('href', orderOf(lot))
    await expect(row.getByRole('link', { name: link === 'Pay' ? 'View order' : 'Pay', exact: true })).toHaveCount(0)
  }
})
