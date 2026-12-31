import { execFileSync } from 'node:child_process'
import { type Browser, expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// Lot 1308 has 47 bids and a price of $128,500. Priya's $131,000 makes it $129,500 with 48 bids.
const porsche = '1989 Porsche 911 Turbo'

const lotDialog = (page: Page) => page.getByRole('dialog', { name: porsche })
const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })
const card = (page: Page) => page.getByRole('main').getByRole('article').filter({ hasText: porsche })
const listing = (page: Page) => page.getByRole('main').getByRole('listitem').filter({ hasText: porsche })

test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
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

/** Priya bids $131,000 on lot 1308 in her own browser, and the API accepts it. */
async function priyaBids(browser: Browser, baseURL: string) {
  const page = await pageFor(browser, baseURL, 'priya@example.com')
  await open(page, '/lots/1308')
  await page.getByRole('textbox', { name: /maximum/ }).fill('$131,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(page.getByRole('dialog', { name: 'Bid accepted' })).toBeVisible()
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  // Under two minutes left, so the bid moves the end.
  sql(
    `UPDATE auctions SET ends_at = now() + interval '90 seconds'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1308`,
  )
})

test('another browser on the lot sees the new price, count and end within a second', async ({
  page,
  browser,
  baseURL,
}) => {
  await open(page, '/lots/1308')
  const lot = lotDialog(page)
  await expect(lot).toContainText('$128,500')
  await expect(lot).toContainText('47 bids')
  const end = lot.locator('time').first()
  const endBefore = await end.getAttribute('datetime')

  await priyaBids(browser, baseURL!)
  await expect(lot).toContainText('$129,500', { timeout: 1000 })
  await expect(lot).toContainText('48 bids', { timeout: 1000 })
  await expect(end).not.toHaveAttribute('datetime', endBefore!, { timeout: 1000 })
  // Still the same page: nothing reloaded it.
  expect(await page.evaluate(() => performance.getEntriesByType('navigation').length)).toBe(1)
})

test('the lot on a card and in the banner both change', async ({ page, browser, baseURL }) => {
  await open(page, '/')
  await expect(banner(page).getByRole('heading')).toHaveText(porsche)
  await expect(banner(page)).toContainText('$128,500')
  await expect(card(page)).toContainText('$128,500 47 bids')
  const bannerEnd = await banner(page).locator('time').getAttribute('datetime')

  await priyaBids(browser, baseURL!)
  await expect(banner(page)).toContainText('$129,500', { timeout: 1000 })
  await expect(card(page)).toContainText('$129,500 48 bids', { timeout: 1000 })
  await expect(banner(page).locator('time')).not.toHaveAttribute('datetime', bannerEnd!, {
    timeout: 1000,
  })
})

test('the seller’s listings change too', async ({ page, context, browser, baseURL }) => {
  await signIn(context, baseURL!, 'garage@example.com')
  await open(page, '/my-listings')
  await expect(listing(page)).toContainText('$128,500 · 47 bids')

  await priyaBids(browser, baseURL!)
  await expect(listing(page)).toContainText('$129,500 · 48 bids', { timeout: 1000 })
})

test('a page asks the API for the lots it shows, and nothing private comes back', async ({
  page,
  browser,
  baseURL,
}) => {
  const asked: unknown[] = []
  const heard: string[] = []
  page.on('websocket', (socket) => {
    socket.on('framesent', ({ payload }) => asked.push(JSON.parse(String(payload))))
    socket.on('framereceived', ({ payload }) => heard.push(String(payload)))
  })
  await open(page, '/')
  await expect.poll(() => asked.length).toBeGreaterThan(0)
  const { lots } = asked.at(-1) as { lots: number[] }
  const shown = await page.getByRole('main').getByRole('article').count()
  expect(lots).toContain(1308)
  expect(lots.length).toBeGreaterThanOrEqual(shown)
  expect(lots.length).toBeLessThanOrEqual(100)

  await priyaBids(browser, baseURL!)
  await expect(card(page)).toContainText('$129,500', { timeout: 1000 })
  for (const message of heard) {
    expect(Object.keys(JSON.parse(message)).sort()).toEqual(
      ['bid_count', 'ends_at', 'increment_cents', 'lot_number', 'price_cents', 'starts_at', 'status'],
    )
    expect(message).not.toContain('131000')
    expect(message).not.toMatch(/priya|leader|maximum|bidder/i)
  }
})
