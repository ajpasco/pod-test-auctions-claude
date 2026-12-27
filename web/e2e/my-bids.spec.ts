import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { type Browser, expect, type Locator, type Page, request, test } from '@playwright/test'
import { type WebSocketRoute } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// The sample lots Priya bids on here:
// - 1308, the Porsche, at $128,500 with a hidden leader at $129,000. Her $131,000 leads at $129,500,
//   and Theo's $140,000 then leads at $131,500.
// - 1291, the Eames chair, at $4,650 with a hidden leader at $5,000. Her $4,800 is outbid at $4,825.
// - 1254, the Technics, which she won at $780 with a maximum of $790.
// - 1309, the radio, at $290 with a hidden leader at $310. Her $300 is outbid at $305, then it closes.
// - 1310, the lamp, at $385 with a hidden leader at $400. Her $390 is outbid, then it is cancelled.
const porsche = '1989 Porsche 911 Turbo'
const eames = 'Eames lounge chair and ottoman'
const technics = 'Technics SL-1200 MK2'
const root = new URL('../../', import.meta.url).pathname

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

/** The title of a sample lot, as the database has it. */
function titleOf(lot: number) {
  const code =
    'import os, psycopg, sys\n' +
    'print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
    '"SELECT title FROM listings WHERE lot_number = %s", (int(sys.argv[1]),)).fetchone()[0])'
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, String(lot)], {
    encoding: 'utf8',
  }).trim()
}

/** Moves these lots' end to a few seconds from now. */
function endSoon(lots: number[], seconds: number) {
  sql(
    `UPDATE auctions SET ends_at = now() + interval '${seconds} seconds'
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

/** A bid through the API, as `email`'s own browser would send it. */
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
  await api.dispose()
}

/** Every live message the page receives, from now on. */
function frames(page: Page) {
  const heard: string[] = []
  page.on('websocket', (socket) => {
    socket.on('framereceived', ({ payload }) => heard.push(String(payload)))
  })
  return heard
}

/** Waits until the page's live connection has said where `lot` stands. */
async function hears(heard: string[], lot: number, standing: string) {
  await expect
    .poll(() =>
      heard.some((frame) => {
        const message = JSON.parse(frame)
        return message.lot_number === lot && message.standing === standing
      }),
    )
    .toBe(true)
}

async function pageFor(browser: Browser, baseURL: string, email: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  await signIn(context, baseURL, email)
  return context.newPage()
}

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

const main = (page: Page) => page.getByRole('main')
const rows = (page: Page) => main(page).getByRole('listitem')
const row = (page: Page, title: string) => rows(page).filter({ has: page.getByRole('link', { name: title }) })
/** A row's label: its word, beside an icon. */
const label = (within: Locator, word: string) => within.getByText(word, { exact: true })

async function expectLabel(within: Locator, word: string) {
  await expect(label(within, word)).toBeVisible()
  await expect(label(within, word).locator('svg')).toHaveCount(1)
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('one lot in each of the five states has its label, price and maximum', async ({ browser, baseURL }) => {
  const radioTitle = titleOf(1309)
  const lampTitle = titleOf(1310)
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  await bid(baseURL!, 'priya@example.com', 1291, 4_800)
  await bid(baseURL!, 'priya@example.com', 1309, 300)
  await bid(baseURL!, 'priya@example.com', 1310, 390)
  endSoon([1309], 0)
  closeWhenDue([1309])
  sql(
    `UPDATE auctions SET status = 'cancelled' FROM listings
     WHERE listings.id = auctions.listing_id AND lot_number = 1310`,
  )
  const page = await pageFor(browser, baseURL!, 'priya@example.com')
  await open(page, '/my-bids')

  await expect(main(page).getByRole('heading', { name: 'My bids', level: 1 })).toBeVisible()
  await expect(rows(page)).toHaveCount(5)
  // The live lots first, the one ending soonest at the top.
  const leading = row(page, porsche)
  await expectLabel(leading, 'Leading')
  await expect(leading).toContainText('$129,500 · your maximum $131,000 ·')
  await expect(leading.locator('time')).toHaveText(/\d+h \d+m/)

  const outbid = row(page, eames)
  await expectLabel(outbid, 'Outbid')
  await expect(outbid).toContainText('$4,825 · your maximum $4,800 ·')
  await expect(outbid.locator('time')).toBeVisible()

  const won = row(page, technics)
  await expectLabel(won, 'Won')
  await expect(won).toContainText('$780 · your maximum $790')
  await expect(won.locator('time')).toHaveCount(0)

  const lost = row(page, radioTitle)
  await expectLabel(lost, 'Lost')
  await expect(lost).toContainText('$305 · your maximum $300')
  await expect(lost.locator('time')).toHaveCount(0)

  const cancelled = row(page, lampTitle)
  await expectLabel(cancelled, 'Cancelled')
  await expect(cancelled).toContainText('Your maximum $390')
  await expect(cancelled.locator('time')).toHaveCount(0)

  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 })
      await checkScreen(page)
      // Time left stays on one line (BUG-5).
      for (const title of [porsche, eames]) {
        const left = row(page, title).getByText(/ left$/)
        expect(await left.evaluate((element) => element.getClientRects().length)).toBe(1)
        const [height, line] = await left.evaluate((element) => [
          element.getBoundingClientRect().height,
          parseFloat(getComputedStyle(element).lineHeight),
        ])
        expect(height).toBeLessThan(line * 1.5)
      }
    }
  }
})

test('three bids on one lot make one row, with the highest maximum', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 129_500)
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  await bid(baseURL!, 'priya@example.com', 1308, 135_000)
  const page = await pageFor(browser, baseURL!, 'priya@example.com')
  await open(page, '/my-bids')
  await expect(row(page, porsche)).toHaveCount(1)
  await expect(row(page, porsche)).toContainText('your maximum $135,000')
  await expectLabel(row(page, porsche), 'Leading')
})

test('selecting a lot opens it', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await pageFor(browser, baseURL!, 'priya@example.com')
  await open(page, '/')
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'My bids' }).click()
  await expect(page).toHaveURL(/\/my-bids$/)
  await row(page, porsche).getByRole('link', { name: porsche }).click()
  await expect(page).toHaveURL(/\/lots\/1308$/)
  await expect(page.getByRole('dialog', { name: porsche })).toBeVisible()
})

test('outbid while the page is open, Leading becomes Outbid within a second', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await pageFor(browser, baseURL!, 'priya@example.com')
  const heard = frames(page)
  await open(page, '/my-bids')
  const porscheRow = row(page, porsche)
  await expectLabel(porscheRow, 'Leading')
  await hears(heard, 1308, 'leading')

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await expect(label(porscheRow, 'Outbid')).toBeVisible({ timeout: 1000 })
  await expect(label(porscheRow, 'Outbid').locator('svg')).toHaveCount(1)
  await expect(porscheRow).toContainText('$131,500 · your maximum $131,000')
  await expect(label(porscheRow, 'Leading')).toHaveCount(0)
})

test('the auction closes while the page is open: Won or Lost, with no countdown', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  await bid(baseURL!, 'priya@example.com', 1291, 4_800)
  const page = await pageFor(browser, baseURL!, 'priya@example.com')
  const heard = frames(page)
  endSoon([1308, 1291], 6)
  await open(page, '/my-bids')
  await hears(heard, 1308, 'leading')
  await expect(row(page, porsche).locator('time')).toBeVisible()
  await expect(row(page, eames).locator('time')).toBeVisible()

  closeWhenDue([1308, 1291])
  await expectLabel(row(page, porsche), 'Won')
  await expectLabel(row(page, eames), 'Lost')
  await expect(row(page, porsche)).toContainText('$129,500 · your maximum $131,000')
  await expect(row(page, porsche).locator('time')).toHaveCount(0)
  await expect(row(page, eames).locator('time')).toHaveCount(0)
  await expect(main(page).getByText(/ left$/)).toHaveCount(0)
})

test('with no bids, it says so and links to the live auctions', async ({ browser, baseURL }) => {
  sql(
    `INSERT INTO users (email, display_name, email_confirmed_at)
     VALUES ('new.bidder@example.com', 'New Bidder', now())`,
  )
  const page = await pageFor(browser, baseURL!, 'new.bidder@example.com')
  await open(page, '/my-bids')
  await expect(main(page).getByRole('heading', { name: 'My bids' })).toBeVisible()
  await expect(main(page).getByText("You haven't bid yet.", { exact: true })).toBeVisible()
  await expect(rows(page)).toHaveCount(0)
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await checkScreen(page)
  }
  await main(page).getByRole('link', { name: 'See live auctions' }).click()
  await expect(page).toHaveURL(/\/$/)
})

test('another account sees only its own bids', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  sql(
    `INSERT INTO users (email, display_name, email_confirmed_at)
     VALUES ('new.bidder@example.com', 'New Bidder', now())`,
  )
  await bid(baseURL!, 'new.bidder@example.com', 1291, 6_000)
  const page = await pageFor(browser, baseURL!, 'new.bidder@example.com')
  await open(page, '/my-bids')
  await expect(rows(page)).toHaveCount(1)
  await expectLabel(row(page, eames), 'Leading')
  await expect(row(page, porsche)).toHaveCount(0)
  await expect(row(page, technics)).toHaveCount(0)
})

test('a visitor is asked to sign in', async ({ page }) => {
  await page.goto('/my-bids')
  await expect(page).toHaveURL(/\/sign-in$/)
})

// STR-63: My bids follows its lots live, 24 a page (REQ-21 AC2, REQ-5 AC2).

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

const pythonCode = python

/** A new account with a bid of $1,000,000 on each of the `count` live lots ending soonest. The
 * bids are dated two minutes back, past the limit of 20 a minute. */
function bidOnMany(email: string, count: number) {
  sql(`INSERT INTO users (email, display_name, email_confirmed_at) VALUES ('${email}', 'Many Bids', now())`)
  python(`
import asyncio, uuid
from datetime import timedelta
from sqlalchemy import select, update
from app.auctions import bidding
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Bid, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    async with sessions() as db:
        user = await db.scalar(select(User.id).where(User.email == ${JSON.stringify(email)}))
        lots = list(await db.scalars(
            select(Auction.id).where(Auction.status == "live").order_by(Auction.ends_at, Auction.id).limit(${count})
        ))
        for auction_id in lots:
            await bidding.place(db, auction_id, user, 1_000_000_00, uuid.uuid4())
            await db.commit()
            await db.execute(update(Bid).where(Bid.auction_id == auction_id)
                .values(accepted_at=Bid.accepted_at - timedelta(minutes=2)))
            await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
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

const pager = (page: Page) => main(page).getByRole('navigation', { name: 'Pages' })
// Tries come at growing waits, so a return can take a few seconds.
const back = { timeout: 15_000 }

test('30 lots: 24 on the first page and 6 on the next, with previous and next', async ({ browser, baseURL }) => {
  addCopies('theo@example.com', 24)
  bidOnMany('many.bids@example.com', 30)
  const page = await pageFor(browser, baseURL!, 'many.bids@example.com')
  await open(page, '/my-bids')
  await expect(rows(page)).toHaveCount(24)
  await expect(pager(page)).toContainText('Page 1 of 2')
  await expect(pager(page).getByRole('button', { name: 'Previous' })).toBeDisabled()
  await pager(page).getByRole('link', { name: 'Next' }).click()
  await expect(page).toHaveURL(/\/my-bids\?page=2$/)
  await expect(rows(page)).toHaveCount(6)
  await expect(pager(page).getByRole('button', { name: 'Next' })).toBeDisabled()
  await pager(page).getByRole('link', { name: 'Previous' }).click()
  await expect(rows(page)).toHaveCount(24)
})

test('outbid, then the lot closes while the page is open: Lost, never the page-load Leading in between', async ({
  browser,
  baseURL,
}) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await pageFor(browser, baseURL!, 'priya@example.com')
  const heard = frames(page)
  await open(page, '/my-bids')
  const porscheRow = row(page, porsche)
  await expectLabel(porscheRow, 'Leading')
  await hears(heard, 1308, 'leading')
  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await expect(label(porscheRow, 'Outbid')).toBeVisible({ timeout: 1000 })

  // Every label the row shows from now on.
  await porscheRow.evaluate((element) => {
    const seen: string[] = []
    ;(window as unknown as { seen: string[] }).seen = seen
    new MutationObserver(() => seen.push(element.textContent ?? '')).observe(element, {
      subtree: true,
      childList: true,
      characterData: true,
    })
  })
  endSoon([1308], 2)
  closeWhenDue([1308])
  await expectLabel(porscheRow, 'Lost')
  const seen = await page.evaluate(() => (window as unknown as { seen: string[] }).seen)
  expect(seen.filter((text) => text.includes('Leading'))).toEqual([])
})

test('the connection drops: prices are marked as last known, then caught up', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await pageFor(browser, baseURL!, 'priya@example.com')
  const live = await cuttable(page)
  await open(page, '/my-bids')
  const porscheRow = row(page, porsche)
  await expect(porscheRow).toContainText('$129,500 · your maximum $131,000')
  await expect(main(page).getByText(/Last known/)).toHaveCount(0)

  await live.cut()
  await expect(main(page).getByRole('status').filter({ hasText: /^Reconnecting$/ })).toBeVisible()
  await expect(porscheRow).toContainText('Last known · $129,500 · your maximum $131,000')
  // A closed lot's price is final, not last known.
  await expect(row(page, technics)).not.toContainText('Last known')
  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  live.restore()

  await expect(porscheRow).toContainText('$131,500 · your maximum $131,000', back)
  await expectLabel(porscheRow, 'Outbid')
  await expect(main(page).getByText(/Last known/)).toHaveCount(0)
  await expect(main(page).getByRole('status').filter({ hasText: /^Reconnecting$/ })).toHaveCount(0)
})

test('a page past the last goes to the last page, never the empty state', async ({ browser, baseURL }) => {
  addCopies('theo@example.com', 24)
  bidOnMany('many.bids@example.com', 30)
  const page = await pageFor(browser, baseURL!, 'many.bids@example.com')
  await open(page, '/my-bids?page=3')
  await expect(page).toHaveURL(/\/my-bids\?page=2$/)
  await expect(rows(page)).toHaveCount(6)
  await expect(pager(page)).toContainText('Page 2 of 2')
  await expect(main(page)).not.toContainText("You haven't bid yet.")
})
