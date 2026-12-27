import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { randomUUID } from 'node:crypto'
import { type Locator, request, type WebSocketRoute } from '@playwright/test'
import { formatPrice } from '../lib/format.ts'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const main = (page: Page) => page.getByRole('main')
const comments = (page: Page) => page.getByRole('list', { name: 'Latest comments' }).getByRole('listitem')
const listings = (page: Page) => page.getByRole('list', { name: 'Listings' }).getByRole('listitem')

test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

const idOf = (email: string) => `(SELECT id FROM users WHERE email = '${email}')`

/** Sells one of Theo's sample lots, and the buyer pays on this day: what STR-32 and STR-43 bring. */
function sell(lot: number, buyer: string, paidOn: string, status = 'paid') {
  sql(
    `WITH sold AS (UPDATE auctions SET status = 'sold', current_price_cents = 78000, bid_count = 9
       FROM listings WHERE listings.id = listing_id AND lot_number = ${lot}
       RETURNING auctions.id, listings.seller_id)
     INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
         seller_amount_cents, status, pay_by_at, paid_at)
       SELECT sold.id, ${idOf(buyer)}, seller_id, 78000, 3900, 74100, '${status}',
         timestamptz '${paidOn}' + interval '1 day',
         CASE WHEN '${status}' = 'paid' THEN timestamptz '${paidOn}' END
       FROM sold`,
  )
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

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a visitor opens the sample seller from "Sold by" on a lot', async ({ page }) => {
  sell(1309, 'maximiliana.f@example.com', '2026-11-20T17:00Z')
  sell(1310, 'priya@example.com', '2026-12-10T17:00Z')
  // The sample ratings are given on the sample sales.
  loadSampleData()

  await page.goto('/lots/1268')
  await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')

  await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Theo Lindqvist')
  await expect(main(page)).toContainText('4.5 · 2 ratings')
  // Only an admin sees the unpaid count (REQ-8 AC4, BUG-112).
  await expect(main(page)).not.toContainText('unpaid')
  await expect(comments(page)).toHaveCount(2)
  await expect(comments(page).first()).toContainText('Slow to reply, but the lens was perfect.')
  await expect(comments(page).first()).toContainText('4 · Dec 2026')
  await expect(comments(page).last()).toContainText('5 · Nov 2026')
  // A comment names no writer (REQ-9 AC2, BUG-110).
  await expect(comments(page).filter({ hasText: 'Priya Raman' })).toHaveCount(0)
  await expect(comments(page).filter({ hasText: 'Maximiliana Featherstonehaugh' })).toHaveCount(0)
  // A comment says nothing of its lot.
  await expect(comments(page).first()).not.toContainText('Lot')
  await expect(listings(page).filter({ hasText: 'Leica M6 Classic' })).toContainText(
    '$2,875 · 19 bids',
  )
  await expect(listings(page).filter({ hasText: 'Leica M6 Classic' })).toContainText('Live')
  // The two sold here, and the sample data's Technics sale. Its lamp's tag says "Unsold".
  await expect(listings(page).filter({ has: page.getByText('Sold', { exact: true }) })).toHaveCount(3)
  await expect(page.getByText('@example.com')).toHaveCount(0)
  await page.screenshot({ path: '../.pod/screenshots/STR-46/after-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/STR-46/after-phone.png', fullPage: true })
  await checkScreens(page)

  // A listing opens its lot.
  await listings(page).getByRole('link', { name: 'Leica M6 Classic' }).click()
  await expect(page.getByRole('dialog')).toContainText('Leica M6 Classic')
})

test('a new account opens its own profile from the profile menu', async ({
  page,
  context,
  baseURL,
}) => {
  // Priya's draft and her bid on a lot show nowhere on her profile.
  sql(`INSERT INTO listings (seller_id, title) VALUES (${idOf('priya@example.com')}, 'Half-written draft')`)
  sell(1302, 'priya@example.com', '2026-12-10T17:00Z', 'awaiting_payment')
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto('/')
  await page.waitForLoadState('networkidle')
  await page.getByRole('button', { name: 'Profile menu' }).click()
  await page.getByRole('navigation', { name: 'Menu' }).getByRole('link', { name: 'My profile' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')

  await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Priya Raman')
  await expect(main(page)).toContainText('No ratings yet.')
  // Not even to the account itself (REQ-8 AC4, BUG-112).
  await expect(main(page)).not.toContainText('unpaid')
  await expect(main(page)).not.toContainText('Half-written draft')
  await expect(main(page)).toContainText('No listings yet.')
  await page.screenshot({ path: '../.pod/screenshots/STR-46/after-empty-desktop.png', fullPage: true })
  await checkScreens(page)
})

/** Priya, with one order Unpaid and one awaiting payment: the ID of her profile. */
function priyaWithAnUnpaidOrder() {
  sell(1309, 'priya@example.com', '2026-11-20T17:00Z', 'unpaid')
  sell(1310, 'priya@example.com', '2026-12-10T17:00Z', 'awaiting_payment')
  execFileSync('bin/sample-admin', { cwd: new URL('../../', import.meta.url).pathname })
  return execFileSync(
    'uv',
    [
      'run',
      '--quiet',
      '--directory',
      '../api',
      'python',
      '-c',
      'import os, psycopg; print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
        `"SELECT id FROM users WHERE email = 'priya@example.com'").fetchone()[0])`,
    ],
    { encoding: 'utf8' },
  ).trim()
}

test('an admin sees how many orders the buyer left unpaid', async ({ page, context, baseURL }) => {
  const id = priyaWithAnUnpaidOrder()
  await signIn(context, baseURL!, 'admin@example.com')

  await page.goto(`/profiles/${id}`)
  const answer = await (await page.request.get(`/api/profiles/${id}`)).json()

  expect(answer.unpaid_order_count).toBe(1)
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await expect(main(page)).toContainText('1 unpaid order')
    await expect(main(page)).not.toContainText('1 unpaid orders')
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-admin-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-admin-phone.png', fullPage: true })
})

// A count that rises 48 hours after a close names that lot's winner (REQ-8 AC4, BUG-112).
for (const viewer of ['visitor', 'member', 'the account itself', 'suspended admin'] as const) {
  test(`a ${viewer} sees no unpaid count`, async ({ page, context, baseURL }) => {
    const id = priyaWithAnUnpaidOrder()
    const email = {
      visitor: null,
      member: 'theo@example.com',
      'the account itself': 'priya@example.com',
      'suspended admin': 'admin@example.com',
    }[viewer]
    if (viewer === 'suspended admin') {
      sql("UPDATE users SET suspended_at = now() WHERE email = 'admin@example.com'")
    }
    if (email) await signIn(context, baseURL!, email)

    await page.goto(`/profiles/${id}`)
    const answer = await (await page.request.get(`/api/profiles/${id}`)).text()

    expect(answer).toContain('Priya Raman')
    expect(answer).not.toContain('unpaid')
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Priya Raman')
      await expect(main(page)).not.toContainText('unpaid')
    }
    if (viewer === 'visitor') {
      await page.setViewportSize({ width: 1280, height: 800 })
      await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-visitor-desktop.png', fullPage: true })
      await page.setViewportSize({ width: 390, height: 800 })
      await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-visitor-phone.png', fullPage: true })
    }
  })
}

test('an unknown or deleted account is not found', async ({ page }) => {
  sql(
    `UPDATE users SET email = NULL, display_name = NULL, password_hash = NULL, deleted_at = now()
       WHERE email = 'garage@example.com'`,
  )
  const deleted = execFileSync(
    'uv',
    [
      'run',
      '--quiet',
      '--directory',
      '../api',
      'python',
      '-c',
      'import os, psycopg; print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
        '"SELECT id FROM users WHERE deleted_at IS NOT NULL").fetchone()[0])',
    ],
    { encoding: 'utf8' },
  ).trim()
  for (const address of ['/profiles/999999', `/profiles/${deleted}`, '/profiles/x']) {
    const response = await page.goto(address)
    expect(response?.status(), address).toBe(404)
    await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Account not found')
    await expect(main(page).getByRole('link', { name: 'See live auctions' })).toBeVisible()
  }
  // A deleted seller's lot names no one to open.
  await page.goto('/lots/1308')
  await expect(page.getByRole('dialog')).toContainText('Sold by Deleted user')
  await expect(page.getByRole('dialog').getByRole('link', { name: 'Deleted user' })).toHaveCount(0)
})

test('a comment names no writer, even one whose account is deleted', async ({ page }) => {
  sell(1309, 'maximiliana.f@example.com', '2026-11-20T17:00Z')
  sell(1310, 'priya@example.com', '2026-12-10T17:00Z')
  loadSampleData()
  sql(
    `UPDATE users SET email = NULL, display_name = NULL, password_hash = NULL, deleted_at = now()
       WHERE email = 'maximiliana.f@example.com'`,
  )

  await page.goto('/lots/1268')
  await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')
  const id = page.url().split('/').pop()
  const answer = await (await page.request.get(`/api/profiles/${id}`)).text()

  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await expect(comments(page)).toHaveCount(2)
    for (const told of ['Priya Raman', 'Maximiliana Featherstonehaugh', 'Deleted user']) {
      await expect(comments(page).filter({ hasText: told })).toHaveCount(0)
    }
    // A comment is its text and its stars and month, with no writer line.
    await expect(comments(page).locator('b')).toHaveCount(0)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-110/after-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-110/after-phone.png', fullPage: true })
  expect(answer).toContain('Slow to reply, but the lens was perfect.')
  for (const told of ['Priya Raman', 'Maximiliana', 'Deleted user', 'writer', 'rater']) {
    expect(answer).not.toContain(told)
  }
})

// STR-64: a profile's listings follow live, 24 a page (REQ-21 AC1, REQ-5 AC1, AC2).

const root = new URL('../../', import.meta.url).pathname
// Tries come at growing waits, so a return can take a few seconds.
const back = { timeout: 15_000 }
const leica = 'Leica M6 Classic'
const listingsPart = (page: Page) => main(page).getByRole('region', { name: 'Listings' })
const pager = (page: Page) => listingsPart(page).getByRole('navigation', { name: 'Pages' })
const row = (page: Page, title: string) =>
  listings(page).filter({ has: page.getByRole('link', { name: title, exact: true }) })
const bids = (count: number) => `${count} ${count === 1 ? 'bid' : 'bids'}`

function python(code: string) {
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code], {
    encoding: 'utf8',
  }).trim()
}

/** The account ID of this email, as in its profile's address. */
function accountOf(email: string) {
  return python(
    'import os, psycopg; print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
      `"SELECT id FROM users WHERE email = '${email}'").fetchone()[0])`,
  )
}

/** Opens the profile of this email's account and waits until the page has settled. */
async function openProfile(page: Page, email: string) {
  await page.goto(`/profiles/${accountOf(email)}`)
  await page.waitForLoadState('networkidle')
}

/** The live messages the page receives. */
function heard(page: Page) {
  const frames: string[] = []
  page.on('websocket', (socket) => socket.on('framereceived', ({ payload }) => frames.push(String(payload))))
  return async (lot: number) => {
    await expect.poll(() => frames.some((frame) => JSON.parse(frame).lot_number === lot)).toBe(true)
  }
}

/**
 * Adds `count` live copies of the Leica, lots 9001 up, listed by `seller` just now and without
 * bids. Each ends a second before the one numbered below it, and all before every sample lot.
 */
function addCopies(seller: string, count: number) {
  python(`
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

/** Moves these lots' end to this far from now, such as '6 seconds'. */
function endIn(lots: number[], interval: string) {
  sql(
    `UPDATE auctions SET ends_at = now() + interval '${interval}'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number IN (${lots.join(', ')})`,
  )
}

/** What the worker's loop does each quarter second, until these lots have closed. */
function closeWhenDue(lots: number[]) {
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
            statuses = set(await db.scalars(
                select(Auction.status).join(Listing, Listing.id == Auction.listing_id)
                .where(Listing.lot_number.in_(${JSON.stringify(lots)}))
            ))
        if "live" not in statuses:
            break
        await asyncio.sleep(0.25)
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

/** A countdown under a day, as 02h 59m 58s, that changes within a couple of seconds. */
async function expectTicking(time: Locator) {
  const underADay = /^\d\dh \d\dm \d\ds$/
  await expect(time).toHaveText(underADay)
  const first = await time.textContent()
  await expect.poll(() => time.textContent(), { timeout: 2500 }).not.toBe(first)
  await expect(time).toHaveText(underADay)
}

// The same live updates for a visitor and for a signed-in member (REQ-21 AC1).
for (const viewer of ['visitor', 'signed-in member'] as const) {
  test(`a bid on one of the profile's live listings changes its price and bid count within a second, for a ${viewer}`, async ({
    page,
    context,
    baseURL,
  }) => {
    if (viewer === 'signed-in member') await signIn(context, baseURL!, 'maximiliana.f@example.com')
    const hears = heard(page)
    await openProfile(page, 'theo@example.com')
    await expect(row(page, leica)).toContainText('$2,875 · 19 bids')
    await hears(1268)

    const now = await bid(baseURL!, 'priya@example.com', 1268, 1_000_000)

    await expect(row(page, leica)).toContainText(`${formatPrice(now.price_cents)} · ${bids(now.bid_count)}`, {
      timeout: 1000,
    })
  })
}

test('a listing closes while the profile is open: Sold or Unsold', async ({ page }) => {
  addCopies('theo@example.com', 1)
  endIn([1268, 9001], '6 seconds')
  const hears = heard(page)
  await openProfile(page, 'theo@example.com')
  await hears(1268)
  await hears(9001)
  await expect(row(page, leica).getByText('Live', { exact: true })).toBeVisible()
  await expect(row(page, 'Leica copy 1').getByText('Live', { exact: true })).toBeVisible()

  closeWhenDue([1268, 9001])

  await expect(row(page, leica).getByText('Sold', { exact: true })).toBeVisible({ timeout: 1000 })
  await expect(row(page, 'Leica copy 1').getByText('Unsold', { exact: true })).toBeVisible({ timeout: 1000 })
  // A closed listing has no time left.
  await expect(row(page, leica).locator('time')).toHaveCount(0)
})

test('30 listings: 24 on the first page and 6 on the next, with previous and next', async ({ page }) => {
  sql(
    `INSERT INTO users (email, display_name, email_confirmed_at)
     VALUES ('many.lots@example.com', 'Many Lots', now())`,
  )
  addCopies('many.lots@example.com', 30)
  await openProfile(page, 'many.lots@example.com')

  await expect(listings(page)).toHaveCount(24)
  await expect(pager(page)).toContainText('Page 1 of 2')
  await expect(pager(page).getByRole('button', { name: 'Previous' })).toBeDisabled()
  await pager(page).getByRole('link', { name: 'Next' }).click()
  await expect(page).toHaveURL(/\/profiles\/\d+\?listings=2$/)
  await expect(listings(page)).toHaveCount(6)
  await expect(pager(page)).toContainText('Page 2 of 2')
  await expect(pager(page).getByRole('button', { name: 'Next' })).toBeDisabled()
  await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Many Lots')
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await checkScreen(page)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await pager(page).getByRole('link', { name: 'Previous' }).click()
  await expect(listings(page)).toHaveCount(24)
})

test('a live listing under a day from its end ticks each second', async ({ page }) => {
  endIn([1268], '3 hours')
  await openProfile(page, 'theo@example.com')

  await expect(row(page, leica).getByRole('paragraph')).toHaveText(/^\$2,875 · 19 bids · \d\dh \d\dm \d\ds left$/)
  await expectTicking(row(page, leica).locator('time'))
})

test('the connection drops: prices are marked as last known, then caught up', async ({ page, baseURL }) => {
  const live = await cuttable(page)
  const hears = heard(page)
  await openProfile(page, 'theo@example.com')
  await hears(1268)
  await expect(row(page, leica)).toContainText('$2,875 · 19 bids')
  await expect(main(page).getByText(/Last known/)).toHaveCount(0)

  await live.cut()
  await expect(main(page).getByRole('status').filter({ hasText: /^Reconnecting$/ })).toBeVisible()
  await expect(row(page, leica)).toContainText('Last known · $2,875 · 19 bids')
  // A closed listing's price is final, not last known.
  await expect(row(page, 'Technics SL-1200 MK2')).not.toContainText('Last known')
  const now = await bid(baseURL!, 'priya@example.com', 1268, 1_000_000)
  live.restore()

  await expect(row(page, leica)).toContainText(`${formatPrice(now.price_cents)} · ${bids(now.bid_count)}`, back)
  await expect(main(page).getByText(/Last known/)).toHaveCount(0)
  await expect(main(page).getByRole('status').filter({ hasText: /^Reconnecting$/ })).toHaveCount(0)
})
