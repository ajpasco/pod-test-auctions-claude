import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { type BrowserContext, expect, type Locator, type Page, request, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// BUG-214: an open receipt follows the bidder's standing live, as the lot does (REQ-5 AC1,
// REQ-21 AC4, REQ-3 AC12). Lot 1308 has 47 bids, a price of $128,500 and a leader, Theo, whose
// hidden maximum is $129,000.

const receipt = (page: Page) => page.getByRole('dialog', { name: /^Bid accepted/ })
const lotDialog = (page: Page) => page.getByRole('dialog', { name: '1989 Porsche 911 Turbo' })
const stillAhead = 'Another bidder is still ahead.'
const root = new URL('../../', import.meta.url).pathname
const second = { timeout: 1000 }
// The outbid notice sits inside the top dialog, so the receipt's own words are matched whole.
const words = (dialog: Locator, text: string) => dialog.getByText(text, { exact: true })

test.use({ timezoneId: 'America/New_York' })

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** A bid through the API, as `email`'s own browser would send it. */
async function bidAs(baseURL: string, email: string, lot: number, dollars: number) {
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

/** Ends lot 1308 in two seconds and runs the worker's closing loop until it has closed. */
function closeSoon() {
  sql(
    `UPDATE auctions SET ends_at = now() + interval '2 seconds'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1308`,
  )
  execFileSync('uv', [
    'run',
    '--quiet',
    '--directory',
    '../api',
    'python',
    '-c',
    `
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
`,
  ])
}

/** Priya bids `amount` on lot 1308 in the browser and her receipt opens. */
async function priyaBids(page: Page, context: BrowserContext, baseURL: string, amount: string) {
  await signIn(context, baseURL, 'priya@example.com')
  await page.goto('/lots/1308')
  await page.waitForLoadState('networkidle')
  await page.getByRole('textbox', { name: /maximum/ }).fill(amount)
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  const done = receipt(page)
  await expect(done).toBeVisible()
  return done
}

test('a rival outbids a leading receipt: it says outbid and offers Raise bid within a second', async ({
  page,
  context,
  baseURL,
}) => {
  // Priya's $140,000 leads at $129,500. Maximiliana's $150,000 then leads at $140,500.
  const done = await priyaBids(page, context, baseURL!, '$140,000')
  await expect(done).toContainText("You're winning")
  await expect(done.getByRole('button', { name: 'View lot' })).toBeVisible()

  await bidAs(baseURL!, 'maximiliana.f@example.com', 1308, 150_000)
  await expect(done).toContainText('$140,500', second)
  await expect(words(done, "You've been outbid")).toBeVisible(second)
  await expect(words(done, "You're winning")).toHaveCount(0)
  await expect(done).toContainText(`1989 Porsche 911 Turbo · Bid 48. ${stillAhead}`)
  await expect(done.getByRole('button', { name: 'Raise bid' })).toBeVisible()
  await expect(done.getByRole('button', { name: 'View lot' })).toHaveCount(0)
  // The lot under it says the same. The receipt sits inside the lot's dialog: one each, both shown.
  await expect(words(lotDialog(page), "You've been outbid").filter({ visible: true })).toHaveCount(2)
})

test('a leading receipt on a lot that closes says "You won", as the lot does', async ({
  page,
  context,
  baseURL,
}) => {
  const done = await priyaBids(page, context, baseURL!, '$140,000')
  await expect(done).toContainText("You're winning")
  closeSoon()

  await expect(done.getByText('Sold', { exact: true })).toBeVisible(second)
  await expect(done).not.toContainText("You're winning")
  // Once the lot behind it has loaded its result.
  await expect(lotDialog(page)).toContainText('You won')
  await expect(done).toContainText('You won')
  await expect(done).not.toContainText("You're winning")
  await expect(done.getByRole('button', { name: 'View lot' })).toBeVisible()
})

test('an outbid receipt on a lot that closes no longer says another bidder is still ahead', async ({
  page,
  context,
  baseURL,
}) => {
  // Priya's $129,000 ties Theo's earlier maximum, so Theo still leads.
  const done = await priyaBids(page, context, baseURL!, '$129,000')
  await expect(done).toContainText(stillAhead)
  closeSoon()

  await expect(done.getByText('Sold', { exact: true })).toBeVisible(second)
  await expect(done).not.toContainText(stillAhead)
  await expect(words(done, "You've been outbid")).toHaveCount(0)
  await expect(words(done, "You're winning")).toHaveCount(0)
  await expect(lotDialog(page)).toContainText(/Winner\s*Bidder/)
  await expect(done).not.toContainText(stillAhead)
  await expect(done).not.toContainText('You won')
  await expect(done.getByRole('button', { name: 'View lot' })).toBeVisible()
  await expect(done.getByRole('button', { name: 'Raise bid' })).toHaveCount(0)
})
