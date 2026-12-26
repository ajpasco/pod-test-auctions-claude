import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { type Browser, expect, type Locator, type Page, request, test } from '@playwright/test'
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
