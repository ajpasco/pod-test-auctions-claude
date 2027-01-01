import { execFileSync } from 'node:child_process'
import { type Browser, expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-82: an open lot's "Bids rise by" follows the price (BUG-190), and a scheduled lot's new
// start and starting price reach open pages without a reload (BUG-128). Sample lot 1312 is Theo's
// scheduled bicycle, with no bids.
const bike = '1982 Masi Gran Criterium'

test.use({ timezoneId: 'America/New_York' })

const lotDialog = (page: Page) => page.getByRole('dialog', { name: bike })
const card = (page: Page) => page.getByRole('main').getByRole('article').filter({ hasText: bike })

/** Runs Python with the API's code on the tests' own database, and gives what it prints. */
function python(code: string, ...args: string[]) {
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, ...args], {
    encoding: 'utf8',
  }).trim()
}

function sql(statement: string) {
  python(
    'import os, psycopg, sys\n' +
      'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])',
    statement,
  )
}

/** The bicycle's start, in milliseconds since 1970, as the database holds it. */
function bikeStart() {
  return Number(
    python(
      'import os, psycopg\n' +
        'print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
        '"SELECT (extract(epoch FROM auctions.starts_at) * 1000)::bigint FROM auctions' +
        ' JOIN listings ON listings.id = listing_id WHERE lot_number = 1312").fetchone()[0])',
    ),
  )
}

/** Opens the bicycle now at a starting price of $995, as the worker would at its start. */
function openBikeAt995() {
  sql(`UPDATE listings SET starting_price_cents = 99500 WHERE lot_number = 1312`)
  sql(
    `UPDATE auctions SET current_price_cents = 99500, starts_at = now() - interval '1 second',
       ends_at = now() - interval '1 second' + interval '3 days'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1312`,
  )
  python(
    'import asyncio\n' +
      'from app.auctions import opening\n' +
      'from app.db.engine import make_engine, make_sessions\n' +
      'from app.settings import get_settings\n' +
      'async def main():\n' +
      '    engine = make_engine(get_settings().database_url.get_secret_value())\n' +
      '    await opening.open_due(make_sessions(engine))\n' +
      '    await engine.dispose()\n' +
      'asyncio.run(main())',
  )
}

/** Opens the bicycle now at the starting price `cents`, as the worker would at its start. */
function openBikeAtPrice(cents: number) {
  sql(`UPDATE listings SET starting_price_cents = ${cents} WHERE lot_number = 1312`)
  sql(
    `UPDATE auctions SET current_price_cents = ${cents}, starts_at = now() - interval '1 second',
       ends_at = now() - interval '1 second' + interval '3 days'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1312`,
  )
  python(
    'import asyncio\n' +
      'from app.auctions import opening\n' +
      'from app.db.engine import make_engine, make_sessions\n' +
      'from app.settings import get_settings\n' +
      'async def main():\n' +
      '    engine = make_engine(get_settings().database_url.get_secret_value())\n' +
      '    await opening.open_due(make_sessions(engine))\n' +
      '    await engine.dispose()\n' +
      'asyncio.run(main())',
  )
}

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

/** A page in a browser of its own, signed in as `email`, or a visitor's. */
async function pageFor(browser: Browser, baseURL: string, email?: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  if (email) await signIn(context, baseURL, email)
  return context.newPage()
}

/** `email` bids `maximum` on the bicycle in their own browser, and the API accepts it. */
async function bids(browser: Browser, baseURL: string, email: string, maximum: string) {
  const page = await pageFor(browser, baseURL, email)
  await open(page, '/lots/1312')
  await page.getByRole('textbox', { name: /maximum/ }).fill(maximum)
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(page.getByRole('dialog', { name: 'Bid accepted' })).toBeVisible()
  await page.context().close()
}

const navigations = (page: Page) => page.evaluate(() => performance.getEntriesByType('navigation').length)

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a bid past $1,000 changes "Bids rise by $10." to "Bids rise by $25." within a second', async ({
  page,
  browser,
  baseURL,
}) => {
  openBikeAt995()
  // The first bid keeps the starting price, $995.
  await bids(browser, baseURL!, 'priya@example.com', '$1,000')
  await open(page, '/lots/1312')
  const lot = lotDialog(page)
  await expect(lot).toContainText('$995')
  await expect(lot.getByText(/^Bids rise by/)).toHaveText('Bids rise by $10.')

  // The lowest next maximum is $1,005, which passes Priya's $1,000.
  await bids(browser, baseURL!, 'maximiliana.f@example.com', '$1,005')
  await expect(lot.getByText(/^Bids rise by/)).toHaveText('Bids rise by $25.', { timeout: 1000 })
  await expect(lot).toContainText('$1,005')
  expect(await navigations(page)).toBe(1)
})

test('a leader’s raise from $995 to $1,000 changes "Bids rise by $10." to "Bids rise by $25." within a second', async ({
  page,
  browser,
  baseURL,
}) => {
  // The founder's case (docs/prd.md, "Leader's raise"): Priya leads at $995 over Maximiliana's
  // $990, so the price is $995. Her raise lets it move a full increment over $990, to $1,000.
  openBikeAtPrice(98500)
  await bids(browser, baseURL!, 'maximiliana.f@example.com', '$990')
  await bids(browser, baseURL!, 'priya@example.com', '$995')
  await open(page, '/lots/1312')
  const lot = lotDialog(page)
  await expect(lot).toContainText('$995')
  await expect(lot.getByText(/^Bids rise by/)).toHaveText('Bids rise by $10.')

  await bids(browser, baseURL!, 'priya@example.com', '$1,200')
  await expect(lot.getByText(/^Bids rise by/)).toHaveText('Bids rise by $25.', { timeout: 1000 })
  await expect(lot).toContainText('$1,000')
  expect(await navigations(page)).toBe(1)
})

test('a scheduled lot’s new start and starting price reach an open lot and its card', async ({
  page,
  browser,
  baseURL,
}) => {
  await open(page, '/?show=scheduled')
  await expect(card(page)).toContainText('$900 Starting price')
  await card(page).getByRole('link', { name: bike }).click()
  const lot = lotDialog(page)
  await expect(lot).toContainText('$900')
  const startBefore = bikeStart()
  const shown = (time: ReturnType<Page['locator']>) => async () =>
    Date.parse((await time.getAttribute('datetime')) ?? '')
  await expect.poll(shown(lot.locator('time').first())).toBe(startBefore)

  // Theo moves the start two days on and lowers the price, in his own browser.
  const theo = await pageFor(browser, baseURL!, 'theo@example.com')
  await open(theo, '/my-listings')
  await theo
    .getByRole('main')
    .getByRole('listitem')
    .filter({ hasText: bike })
    .getByRole('link', { name: 'Edit' })
    .click()
  await expect(theo.getByRole('heading', { name: 'Edit listing', level: 1 })).toBeVisible()
  await theo.waitForLoadState('networkidle')
  const start = new Date(Date.now() + 2 * 24 * 3600_000)
  const day = (part: number) => String(part).padStart(2, '0')
  const local = `${start.getFullYear()}-${day(start.getMonth() + 1)}-${day(start.getDate())}T19:05`
  const field = (name: string) => theo.getByRole('main').getByLabel(name, { exact: true })
  await field('Start time').fill(local)
  await field('Starting price').fill('$950')
  await theo.getByRole('main').getByRole('button', { name: 'Save changes' }).click()
  await expect(theo.getByRole('main').getByText('Changes saved.')).toBeVisible()
  const startAfter = bikeStart()
  expect(startAfter).not.toBe(startBefore)

  await expect(lot).toContainText('$950', { timeout: 1000 })
  await expect.poll(shown(lot.locator('time').first()), { timeout: 1000 }).toBe(startAfter)
  await expect(card(page)).toContainText('$950 Starting price', { timeout: 1000 })
  await expect.poll(shown(card(page).locator('time')), { timeout: 1000 }).toBe(startAfter)
  await expect(card(page)).toContainText('7:05 PM')
  expect(await navigations(page)).toBe(1)
})
