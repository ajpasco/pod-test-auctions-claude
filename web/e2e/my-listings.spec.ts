import { execFileSync } from 'node:child_process'
import { createServer } from 'node:http'
import { randomUUID } from 'node:crypto'
import { expect, type Page, test } from '@playwright/test'
import { request, type WebSocketRoute } from '@playwright/test'
import { formatPrice } from '../lib/format.ts'
import { truncate } from './support/database.ts'
import { FrontEnd, port } from './support/front-end.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const heading = (page: Page) => page.getByRole('heading', { name: 'My listings', level: 1 })
const rows = (page: Page) => page.getByRole('main').getByRole('listitem')
const sellLink = (page: Page) => page.getByRole('main').getByRole('link', { name: 'Sell an item' })
const nothingYet = "You haven't listed anything yet."

// The seller is in New York, and the computer that runs the tests may not be.
test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database. */
function runSql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

const idOf = (email: string) => `(SELECT id FROM users WHERE email = '${email}')`

/** Gives a sample lot to Priya, who has none, with its auction changed. */
const giveToPriya = (lot: number, minutesAgo: number, auction: string) =>
  runSql(
    `WITH lot AS (UPDATE listings SET seller_id = ${idOf('priya@example.com')},
         published_at = now() - interval '${minutesAgo} minutes'
       WHERE lot_number = ${lot} RETURNING id)
     UPDATE auctions SET ${auction} FROM lot WHERE listing_id = lot.id`,
  )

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

async function openMyListings(page: Page) {
  await page.goto('/my-listings')
  await page.waitForLoadState('networkidle')
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a seller opens the page from the profile menu and reads a listing in each status', async ({
  page,
  context,
  baseURL,
}) => {
  giveToPriya(1268, 1, "current_price_cents = 287500, bid_count = 19, ends_at = now() + interval '341 minutes 59 seconds'")
  giveToPriya(1312, 2, "starts_at = '2099-12-21T00:05Z', ends_at = '2099-12-24T00:05Z'")
  giveToPriya(1309, 3, "status = 'sold', current_price_cents = 78000, bid_count = 1")
  giveToPriya(1310, 4, "status = 'unsold', current_price_cents = 4500, bid_count = 0")
  giveToPriya(1302, 5, "status = 'cancelled', current_price_cents = 6000, bid_count = 0")
  runSql(
    `INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
         seller_amount_cents, status, pay_by_at)
       SELECT auctions.id, ${idOf('theo@example.com')}, seller_id, 78000, 3900, 74100, 'paid', now()
       FROM auctions JOIN listings ON listings.id = listing_id WHERE lot_number = 1309`,
  )
  // The longest title, as one word.
  runSql(`UPDATE listings SET title = '${'W'.repeat(80)}' WHERE lot_number = 1302`)
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto('/settings')
  await page.waitForLoadState('networkidle')
  await page.getByRole('button', { name: 'Profile menu' }).click()
  await page.getByRole('navigation', { name: 'Menu' }).getByRole('link', { name: 'My listings' }).click()
  await expect(page).toHaveURL('/my-listings')
  await expect(page).toHaveTitle('My listings · Lotline')
  await expect(heading(page)).toBeVisible()
  await expect(sellLink(page)).toHaveAttribute('href', '/sell')

  const expected = [
    [1268, 'Leica M6 Classic', /^\$2,875 · 19 bids · 05h 4[01]m \d\ds left$/, 'Live'],
    [1312, '1982 Masi Gran Criterium', '$900 · starts Dec 20, 7:05 PM EST', 'Scheduled'],
    [1309, 'Braun T3 pocket radio', '$780 · 1 bid · Paid', 'Sold'],
    [1310, 'Noguchi Akari floor lamp', '$45 · 0 bids', 'Unsold'],
    [1302, 'W'.repeat(80), '$60 · 0 bids', 'Cancelled'],
  ] as const
  await expect(rows(page)).toHaveCount(expected.length)
  for (const [index, [lot, title, terms, status]] of expected.entries()) {
    const row = rows(page).nth(index)
    const link = row.getByRole('link', { name: title })
    await expect(link).toHaveAttribute('href', `/lots/${lot}`)
    // Every title looks like the link it is (BUG-5).
    await expect(link).toHaveCSS('text-decoration-line', 'underline')
    await expect(row.getByRole('paragraph')).toHaveText(terms)
    await expect(row.getByText(status, { exact: true })).toBeVisible()
    const photo = row.getByRole('img', { name: title })
    await expect
      .poll(() => photo.evaluate((image: HTMLImageElement) => image.naturalWidth))
      .toBeGreaterThan(0)
  }
  await checkScreens(page)

  // A title on several lines stays clear of the price under it.
  await page.setViewportSize({ width: 390, height: 800 })
  const gap = await rows(page).last().evaluate((row) => {
    const title = document.createRange()
    title.selectNodeContents(row.querySelector('a')!)
    return row.querySelector('p')!.getBoundingClientRect().top - title.getBoundingClientRect().bottom
  })
  expect(gap).toBeGreaterThanOrEqual(0)

  await rows(page).first().getByRole('link').click()
  await expect(page).toHaveURL('/lots/1268')
})

test('a draft is not listed until it is published, and the published dialog leads here', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openMyListings(page)
  await expect(heading(page)).toBeVisible()
  await expect(page.getByText(nothingYet)).toBeVisible()
  await expect(rows(page)).toHaveCount(0)
  await expect(sellLink(page)).toHaveCount(1)
  await checkScreens(page)
  await sellLink(page).click()
  await expect(page).toHaveURL('/sell')
  await expect(page.getByRole('main').getByLabel('Title', { exact: true })).toBeVisible()

  runSql(
    "UPDATE listings SET title = 'Minolta CLE', description = 'With its case.', " +
      "category = 'Cameras', location = 'Boulder, CO', starting_price_cents = 50000, " +
      "length_days = 3 WHERE status = 'draft'",
  )
  runSql(
    'INSERT INTO listing_photos (listing_id, position, upload_key, checked_at, small_key, ' +
      "medium_key, large_key) SELECT draft.id, 1, 'uploads/test', now(), small_key, medium_key, " +
      'large_key FROM listings draft, listing_photos JOIN listings lot ON lot.id = listing_id ' +
      "WHERE draft.status = 'draft' AND lot.lot_number = 1268",
  )
  await openMyListings(page)
  await expect(page.getByText(nothingYet)).toBeVisible()

  await page.goto('/sell')
  await page.waitForLoadState('networkidle')
  await page.getByRole('button', { name: 'Preview' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('button', { name: 'Publish' }).click()
  await expect(dialog).toHaveAccessibleName('Your listing is published')
  await checkScreens(page)
  await dialog.getByRole('link', { name: 'See my listings' }).click()
  await expect(page).toHaveURL('/my-listings')
  await expect(dialog).toHaveCount(0)
  await expect(rows(page)).toHaveCount(1)
  await expect(rows(page)).toContainText('Minolta CLE')
  await expect(rows(page)).toContainText('$500 · 0 bids · ')
  await expect(rows(page)).toContainText('Live')
})

test('a visitor is asked to sign in', async ({ page }) => {
  await page.goto('/my-listings')
  await expect(page).toHaveURL('/sign-in')
  await expect(page.getByRole('heading', { name: 'Sign in', level: 1 })).toBeVisible()
})

test('when the API is down, the page says so and can be tried again', async ({ page, context }) => {
  // Passes calls on to the API, except those for the listings while it is down.
  let down = true
  const api = createServer(async (request, response) => {
    if (down && request.url?.split('?')[0] === '/api/my-listings') return response.destroy()
    const answer = await fetch(`${process.env.API_INTERNAL_URL}${request.url}`, {
      headers: { cookie: request.headers.cookie ?? '' },
    })
    response.writeHead(answer.status, { 'content-type': 'application/json' })
    response.end(await answer.text())
  })
  await new Promise<void>((resolve) => api.listen(port(4), '127.0.0.1', resolve))
  const frontEnd = new FrontEnd(port(3), { API_INTERNAL_URL: `http://127.0.0.1:${port(4)}` })
  try {
    await frontEnd.ready()
    await signIn(context, frontEnd.url, 'garage@example.com')
    await page.goto(`${frontEnd.url}/my-listings`)
    await page.waitForLoadState('networkidle')
    await expect(page.getByText("That didn't go through. Try again.")).toBeVisible()
    await expect(page.getByText(nothingYet)).toHaveCount(0)
    await checkScreens(page)
    down = false
    await page.getByRole('button', { name: 'Try again' }).click()
    await expect(rows(page)).toHaveCount(1)
    await expect(rows(page)).toContainText('1989 Porsche 911 Turbo')
  } finally {
    await frontEnd.stop()
    api.closeAllConnections()
    api.close()
  }
})

// STR-63: My listings follows its lots live, 24 a page (REQ-21 AC2, REQ-5 AC2).

function pythonCode(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

/**
 * Adds `count` live copies of the Leica, lots 9001 up, listed by `seller` just now. Each ends a
 * second before the one numbered below it, and all before every sample lot, so the copies come
 * first when the soonest ending lead.
 */
function addCopies(seller: string, count: number) {
  pythonCode(`
import asyncio
from datetime import timedelta
from sqlalchemy import func, select
from app.auctions import scheduling
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, ListingPhoto, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    async with sessions() as db:
        seller = await db.scalar(select(User.id).where(User.email == ${JSON.stringify(seller)}))
        photo = await db.scalar(
            select(ListingPhoto).join(Listing, Listing.id == ListingPhoto.listing_id)
            .where(Listing.lot_number == 1268).order_by(ListingPhoto.position).limit(1)
        )
        soonest = await db.scalar(select(func.min(Auction.ends_at)).where(Auction.status == "live"))
        for n in range(1, ${count} + 1):
            listing = Listing(
                seller_id=seller, lot_number=9000 + n, title=f"Leica copy {n}", description="A copy.",
                category="Cameras", location="Boulder, CO", starting_price_cents=100_00, length_days=3,
                status="published", published_at=func.now(),
            )
            db.add(listing)
            await db.flush()
            db.add(ListingPhoto(
                listing_id=listing.id, position=1, upload_key=f"uploads/copy-{n}", checked_at=func.now(),
                small_key=photo.small_key, medium_key=photo.medium_key, large_key=photo.large_key,
            ))
            auction = await scheduling.schedule(db, listing)
            auction.ends_at = soonest - timedelta(seconds=n)
            await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
}

const root = new URL('../../', import.meta.url).pathname
// Tries come at growing waits, so a return can take a few seconds.
const back = { timeout: 15_000 }
const pager = (page: Page) => page.getByRole('main').getByRole('navigation', { name: 'Pages' })
const row = (page: Page, title: string) => rows(page).filter({ has: page.getByRole('link', { name: title, exact: true }) })
const bids = (count: number) => `${count} ${count === 1 ? 'bid' : 'bids'}`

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
  const now: { price_cents: number; bid_count: number; title: string } = await (
    await api.get(`/api/lots/${lot}`)
  ).json()
  await api.dispose()
  return now
}

/** The page's live connection, through a switch that can cut it and let it back. */
async function cuttable(page: Page) {
  let cut = false
  const open: WebSocketRoute[] = []
  await page.routeWebSocket(/\/ws$/, (socket) => {
    if (cut) {
      void socket.close()
      return
    }
    const server = socket.connectToServer()
    socket.onMessage((message) => server.send(message))
    server.onMessage((message) => socket.send(message))
    open.push(socket)
  })
  return {
    async cut() {
      cut = true
      for (const socket of open.splice(0)) await socket.close()
    },
    restore() {
      cut = false
    },
  }
}

/** What the worker's loop does each quarter second, until lot 1312 has opened. */
function openWhenDue() {
  pythonCode(`
import asyncio
from sqlalchemy import select
from app.auctions import opening
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    for _ in range(80):
        await opening.open_due(sessions)
        async with sessions() as db:
            status = await db.scalar(
                select(Auction.status).join(Listing, Listing.id == Auction.listing_id)
                .where(Listing.lot_number == 1312)
            )
        if status == "live":
            break
        await asyncio.sleep(0.25)
    await engine.dispose()

asyncio.run(main())
`)
}

test('37 listings: 24 on the first page and 13 on the next, with previous and next', async ({
  page,
  context,
  baseURL,
}) => {
  addCopies('theo@example.com', 24)
  await signIn(context, baseURL!, 'theo@example.com')
  await openMyListings(page)
  await expect(rows(page)).toHaveCount(24)
  await expect(pager(page)).toContainText('Page 1 of 2')
  await expect(pager(page).getByRole('button', { name: 'Previous' })).toBeDisabled()
  await pager(page).getByRole('link', { name: 'Next' }).click()
  await expect(page).toHaveURL(/\/my-listings\?page=2$/)
  await expect(rows(page)).toHaveCount(13)
  await expect(pager(page)).toContainText('Page 2 of 2')
  await expect(pager(page).getByRole('button', { name: 'Next' })).toBeDisabled()
  await pager(page).getByRole('link', { name: 'Previous' }).click()
  await expect(rows(page)).toHaveCount(24)
})

test("a bid on the seller's listing changes its price and bid count within a second", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'theo@example.com')
  const frames: string[] = []
  page.on('websocket', (socket) => socket.on('framereceived', ({ payload }) => frames.push(String(payload))))
  await openMyListings(page)
  await expect.poll(() => frames.some((frame) => JSON.parse(frame).lot_number === 1268)).toBe(true)
  const now = await bid(baseURL!, 'priya@example.com', 1268, 1_000_000)
  const shown = row(page, now.title)
  await expect(shown).toContainText(`${formatPrice(now.price_cents)} · ${bids(now.bid_count)}`, { timeout: 1000 })
})

test('a Scheduled listing opens while the page is open: Live, with no bid count until its first bid', async ({
  page,
  context,
  baseURL,
}) => {
  runSql(
    `UPDATE auctions SET starts_at = now() + interval '4 seconds', ends_at = now() + interval '3 days 4 seconds'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1312`,
  )
  await signIn(context, baseURL!, 'theo@example.com')
  await openMyListings(page)
  const masi = row(page, '1982 Masi Gran Criterium')
  await expect(masi.getByText('Scheduled', { exact: true })).toBeVisible()
  await expect(masi.getByRole('paragraph')).toHaveText(/^\$900 · starts /)

  openWhenDue()
  await expect(masi.getByText('Live', { exact: true })).toBeVisible({ timeout: 1000 })
  await expect(masi.getByRole('paragraph')).toHaveText(/^\$900 · .+ left$/)
  await expect(masi.getByRole('paragraph')).not.toContainText('bid')

  await bid(baseURL!, 'priya@example.com', 1312, 950)
  await expect(masi.getByRole('paragraph')).toContainText('$900 · 1 bid · ', { timeout: 1000 })
})

test('the connection drops: prices are marked as last known, then caught up', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'theo@example.com')
  const live = await cuttable(page)
  await openMyListings(page)
  const lot = await (await page.request.get('/api/lots/1268')).json()
  const leica = row(page, lot.title)
  await expect(leica).toContainText(`${formatPrice(lot.price_cents)} · ${bids(lot.bid_count)}`)
  await expect(page.getByRole('main').getByText(/Last known/)).toHaveCount(0)

  await live.cut()
  await expect(page.getByRole('main').getByRole('status').filter({ hasText: /^Reconnecting$/ })).toBeVisible()
  await expect(leica).toContainText(`Last known · ${formatPrice(lot.price_cents)} · ${bids(lot.bid_count)}`)
  // A closed listing's price is final, not last known.
  await expect(rows(page).filter({ hasText: 'Sold' }).first()).not.toContainText('Last known')
  const now = await bid(baseURL!, 'priya@example.com', 1268, 1_000_000)
  live.restore()

  await expect(leica).toContainText(`${formatPrice(now.price_cents)} · ${bids(now.bid_count)}`, back)
  await expect(page.getByRole('main').getByText(/Last known/)).toHaveCount(0)
  await expect(page.getByRole('main').getByRole('status').filter({ hasText: /^Reconnecting$/ })).toHaveCount(0)
})

test('a page past the last goes to the last page, never the empty state', async ({ page, context, baseURL }) => {
  addCopies('theo@example.com', 24)
  await signIn(context, baseURL!, 'theo@example.com')
  await page.goto('/my-listings?page=3')
  await expect(page).toHaveURL(/\/my-listings\?page=2$/)
  await expect(rows(page)).toHaveCount(13)
  await expect(pager(page)).toContainText('Page 2 of 2')
  await expect(page.getByRole('main')).not.toContainText(nothingYet)
})
