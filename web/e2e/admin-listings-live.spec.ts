import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { expect, type Page, request, test } from '@playwright/test'
import { formatPrice } from '../lib/format.ts'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-83, BUG-223: each row of Admin · Listings follows its lot live, as My listings does, and
// the Remove dialog uses the row's current values (REQ-5 AC1, REQ-11 AC1;
// docs/mockup.html#a-listings, #a-remove).

const root = new URL('../../', import.meta.url).pathname
const shots = '../.pod/screenshots/STR-83'
const RADIO = 'Braun T3 pocket radio'
const WATCH = 'Dive watch, unsigned dial'
// A live update comes within a second (REQ-5 AC1).
const second = { timeout: 1000 }

function python(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

/** Theo's live dive watch, lot 9001, with no bids. */
function addWatch() {
  python(`
import asyncio
from sqlalchemy import func, select
from app.auctions import scheduling
from app.db.engine import make_engine, make_sessions
from app.db.models import Listing, ListingPhoto, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        seller = await db.scalar(select(User.id).where(User.email == "theo@example.com"))
        photo = await db.scalar(
            select(ListingPhoto).join(Listing, Listing.id == ListingPhoto.listing_id)
            .where(Listing.lot_number == 1304).order_by(ListingPhoto.position).limit(1)
        )
        listing = Listing(
            seller_id=seller, lot_number=9001, title=${JSON.stringify(WATCH)},
            description="Steel case, unsigned dial.", category="Watches", location="Salem, OR",
            starting_price_cents=200_00, length_days=3, status="published", published_at=func.now(),
        )
        db.add(listing)
        await db.flush()
        db.add(ListingPhoto(
            listing_id=listing.id, position=1, upload_key="uploads/dive-watch", checked_at=func.now(),
            small_key=photo.small_key, medium_key=photo.medium_key, large_key=photo.large_key,
        ))
        await scheduling.schedule(db, listing)
        await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
}

/** Ends lot 1309 a moment ago and closes it, as the worker would. */
function closeRadio() {
  python(`
import asyncio
from datetime import timedelta
from sqlalchemy import select, update
from app.auctions import closing
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        auction_id = await db.scalar(
            select(Auction.id).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == 1309)
        )
        await db.execute(
            update(Auction).where(Auction.id == auction_id)
            .values(ends_at=Auction.starts_at + timedelta(seconds=1))
        )
        await db.commit()
        await closing.close(db, auction_id)
        await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
}

/** A bid through the API, as `email`'s own browser would send it. Returns the lot as it is now. */
async function bid(baseURL: string, email: string, lot: number, dollars: number) {
  const token = execFileSync('bin/sample-session', [email], { cwd: root, encoding: 'utf8' }).trim()
  const api = await request.newContext({
    baseURL,
    extraHTTPHeaders: { Cookie: `lotline_session=${token}`, Origin: baseURL },
  })
  const { csrf_token } = await (await api.get('/api/session')).json()
  const { auction_id } = await (await api.get(`/api/lots/${lot}`)).json()
  const answer = await api.post(`/api/auctions/${auction_id}/bids`, {
    headers: { 'X-CSRF-Token': csrf_token },
    data: { maximum_cents: dollars * 100, client_token: randomUUID() },
  })
  expect(answer.status(), await answer.text()).toBe(201)
  const now: { price_cents: number; bid_count: number } = await (await api.get(`/api/lots/${lot}`)).json()
  await api.dispose()
  return now
}

const main = (page: Page) => page.getByRole('main')
const row = (page: Page, title: string) =>
  main(page)
    .getByRole('listitem')
    .filter({ has: page.getByRole('link', { name: title, exact: true }) })
const dialog = (page: Page) => page.getByRole('dialog', { name: 'Remove this listing?' })
const bids = (count: number) => `${count} ${count === 1 ? 'bid' : 'bids'}`

/**
 * Opens the listings that match `search`, and waits until the live connection has sent the
 * state of `lot`, so an update after it reaches the page.
 */
async function openListings(page: Page, search: string, lot: number) {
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
  await page.goto(`/admin/listings?search=${encodeURIComponent(search)}`)
  await expect(main(page).getByRole('heading', { name: 'Listings', level: 1 })).toBeVisible()
  await followed
}

/** Each width, in light and dark, with a screenshot of each width in light. */
async function checkScreens(page: Page, name: string) {
  for (const [width, label] of [
    [1280, 'desktop'],
    [390, 'phone'],
  ] as const) {
    await page.setViewportSize({ width, height: 800 })
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      await checkScreen(page)
    }
    await page.emulateMedia({ colorScheme: 'light' })
    await page.screenshot({ path: `${shots}/after-${name}-${label}.png` })
  }
  await page.setViewportSize({ width: 1280, height: 800 })
}

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
  await signIn(context, baseURL!, 'admin@example.com')
})

test("a bid moves the row's price and bid count within a second, with no reload", async ({
  page,
  baseURL,
}) => {
  await openListings(page, 'braun', 1309)
  await expect(row(page, RADIO)).toContainText('Lot 1309 · $290 · 12 bids')
  const now = await bid(baseURL!, 'priya@example.com', 1309, 400)
  expect(now.bid_count).toBe(13)
  await expect(row(page, RADIO)).toContainText(
    `Lot 1309 · ${formatPrice(now.price_cents)} · ${bids(now.bid_count)}`,
    second,
  )
  await expect(row(page, RADIO).getByText('Live', { exact: true })).toBeVisible()
  await checkScreens(page, 'admin-listings-live')
})

test('the first bid while Remove is open makes the dialog name the bidders', async ({ page, baseURL }) => {
  addWatch()
  await openListings(page, '9001', 9001)
  await row(page, WATCH).getByRole('button', { name: 'Remove' }).click()
  await expect(dialog(page)).toContainText(
    `${WATCH} has no bids. The auction will be cancelled, and the seller will get an email.`,
  )
  await bid(baseURL!, 'priya@example.com', 9001, 250)
  await expect(dialog(page)).toContainText(
    `${WATCH} has 1 bid. The auction will be cancelled, and the seller and bidders will get an email.`,
    second,
  )
  await expect(dialog(page)).not.toContainText('the seller will get an email.')
  await expect(dialog(page).getByRole('button', { name: 'Remove listing' })).toBeEnabled()
  await checkScreens(page, 'admin-remove-live')
})

test('with no bid arriving, the dialog says only the seller is told', async ({ page }) => {
  addWatch()
  await openListings(page, '9001', 9001)
  await expect(row(page, WATCH)).toContainText('Lot 9001 · $200 · no bids')
  await row(page, WATCH).getByRole('button', { name: 'Remove' }).click()
  await expect(dialog(page)).toContainText(
    `${WATCH} has no bids. The auction will be cancelled, and the seller will get an email.`,
  )
  await expect(dialog(page)).not.toContainText('bidders')
})

test("the lot closing while its row is shown moves the row's status to Sold within a second", async ({
  page,
}) => {
  await openListings(page, 'braun', 1309)
  const radio = row(page, RADIO)
  await expect(radio.getByText('Live', { exact: true })).toBeVisible()
  await expect(radio.getByRole('button', { name: 'Remove' })).toBeVisible()
  closeRadio()
  await expect(radio.getByText('Sold', { exact: true })).toBeVisible(second)
  // An ended lot can't be removed, so its button goes too.
  await expect(radio.getByRole('button', { name: 'Remove' })).toHaveCount(0)
})
