import { execFileSync } from 'node:child_process'
import { type APIRequestContext, type Browser, expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// Lot 1308, the Porsche, ends in 3 hours 20 minutes and is the first featured lot. Its seller is
// garage@example.com. Priya has no bids.
const porsche = '1989 Porsche 911 Turbo'
const underADay = /^\d\dh \d\dm \d\ds$/

const main = (page: Page) => page.getByRole('main')
const cards = (page: Page) => main(page).getByRole('article')
const card = (page: Page, title: string) => cards(page).filter({ has: page.getByRole('heading', { name: title }) })
const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })
const lotDialog = (page: Page) => page.getByRole('dialog', { name: porsche })
const review = (page: Page) => page.getByRole('dialog', { name: 'Review bid' })
const receipt = (page: Page) => page.getByRole('dialog', { name: 'Bid accepted' })
const row = (page: Page, title: string) =>
  main(page).getByRole('listitem').filter({ has: page.getByRole('link', { name: title }) })

test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** Moves a lot's end to a time from now, in PostgreSQL's words: '10 hours 3 seconds'. */
const endIn = (lot: number, interval: string) =>
  sql(
    `UPDATE auctions SET ends_at = date_trunc('milliseconds', clock_timestamp() + interval '${interval}') ` +
      `FROM listings WHERE listings.id = auctions.listing_id AND lot_number = ${lot}`,
  )

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function pageFor(browser: Browser, baseURL: string, email: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  await signIn(context, baseURL, email)
  return context.newPage()
}

/** The countdown shows a time under a day, and within two seconds shows another. */
async function expectTicking(time: Locator, place: string, shape = underADay) {
  await expect(time, place).toHaveText(shape)
  const first = await time.textContent()
  await expect.poll(() => time.textContent(), { message: place, timeout: 2500 }).not.toBe(first)
  await expect(time, place).toHaveText(shape)
}

/** A countdown's text in seconds: 2d 4h, 02h 25m 37s, 12m 30s or 45s. */
function secondsIn(text: string) {
  const units: Record<string, number> = { d: 86_400, h: 3600, m: 60, s: 1 }
  let total = 0
  for (const [, count, unit] of text.matchAll(/(\d+)([dhms])/g)) total += Number(count) * units[unit]
  return total
}

/** How far the first card's countdown is from the server's time left, in seconds. */
async function secondsOff(page: Page, request: APIRequestContext) {
  const sent = Date.now()
  const { now, lots } = await (await request.get('/api/lots')).json()
  const serverIsAhead = Date.parse(now) - (sent + Date.now()) / 2
  const asked = Date.now()
  const text = (await cards(page).first().locator('time').textContent())!
  const left = (Date.parse(lots[0].ends_at) - (asked + Date.now()) / 2 - serverIsAhead) / 1000
  // The countdown drops the part of a second, so the middle of the one it shows is compared.
  return Math.abs(secondsIn(text) + 0.5 - left)
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a lot ending in 3 hours ticks each second in each of the eight places', async ({
  page,
  context,
  browser,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/')
  await expectTicking(card(page, porsche).locator('time'), 'card')
  await expectTicking(banner(page).locator('time'), 'banner')

  await card(page, porsche).getByRole('link').first().click()
  await expect(lotDialog(page)).toBeVisible()
  await expectTicking(lotDialog(page).locator('time').first(), 'lot')
  await lotDialog(page).getByRole('button', { name: `Watch ${porsche}`, exact: true }).click()
  await expect(lotDialog(page).getByRole('button', { name: `Stop watching ${porsche}` })).toBeVisible()

  await lotDialog(page).getByRole('textbox', { name: /maximum/ }).fill('131000')
  await lotDialog(page).getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toBeVisible()
  await expectTicking(review(page).locator('time'), 'bid review')
  await review(page).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(receipt(page)).toBeVisible()

  await open(page, '/watchlist')
  await expectTicking(card(page, porsche).locator('time'), 'Watchlist')
  await open(page, '/my-bids')
  await expectTicking(row(page, porsche).locator('time'), 'My bids')

  const seller = await pageFor(browser, baseURL!, 'garage@example.com')
  await open(seller, '/my-listings')
  await expectTicking(row(seller, porsche).locator('time'), 'My listings')
  await seller.context().close()

  // The receipt shows time left only for a bid that extends the auction, to 2 minutes.
  endIn(1308, '1 minute')
  await open(page, '/lots/1308')
  await lotDialog(page).getByRole('textbox', { name: /maximum/ }).fill('140000')
  await lotDialog(page).getByRole('button', { name: 'Review bid' }).click()
  await review(page).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(receipt(page)).toBeVisible()
  await expectTicking(receipt(page).locator('time'), 'receipt', /^\dm \d\ds$/)
})

test('at 390 wide, a card ticking from 10h 00m 00s to 09h 59m 59s stays on one line at one width', async ({
  page,
}) => {
  endIn(1306, '10 hours 4 seconds')
  await page.setViewportSize({ width: 390, height: 800 })
  await open(page, '/')
  const time = card(page, 'Hasselblad 500C/M').locator('time')
  await expect(time).toHaveText(/^10h 00m 0\ds$/)
  const measure = () =>
    time.evaluate((element) => ({
      width: element.getBoundingClientRect().width,
      lines: element.getClientRects().length,
      height: element.getBoundingClientRect().height,
      lineHeight: parseFloat(getComputedStyle(element).lineHeight) || parseFloat(getComputedStyle(element).fontSize) * 1.5,
    }))
  const before = await measure()
  await expect(time).toHaveText('09h 59m 59s', { timeout: 8000 })
  const after = await measure()
  for (const box of [before, after]) {
    expect(box.lines).toBe(1)
    expect(box.height).toBeLessThan(box.lineHeight * 1.5)
  }
  expect(after.width).toBe(before.width)
})

test("with the device's clock an hour wrong, and jumping back while the page is open, the countdown follows the server", async ({
  page,
  request,
}) => {
  await page.clock.install({ time: Date.now() + 60 * 60_000 })
  await open(page, '/')
  await expect.poll(() => secondsOff(page, request)).toBeLessThan(1)
  // The device corrects its own clock (BUG-87).
  await page.clock.setSystemTime(Date.now())
  await page.waitForTimeout(1500)
  await expect.poll(() => secondsOff(page, request)).toBeLessThan(1)
  // And an hour the other way.
  await page.clock.setSystemTime(Date.now() - 60 * 60_000)
  await page.waitForTimeout(1500)
  await expect.poll(() => secondsOff(page, request)).toBeLessThan(1)
})

test("when the first tries to read the server's time fail, it keeps trying until one answers", async ({
  page,
  request,
}) => {
  // The page takes 4 seconds to arrive, so the time it was made at is 4 seconds old (BUG-87).
  await page.route('/', async (route) => {
    const response = await route.fetch()
    await new Promise((resolve) => setTimeout(resolve, 4000))
    await route.fulfill({ response })
  })
  let refused = 0
  await page.route(/\/api\/lots(\?|$)/, (route) => {
    if (refused < 3) {
      refused++
      return route.abort()
    }
    return route.continue()
  })
  await page.goto('/')
  await expect.poll(() => refused).toBe(3)
  await expect.poll(() => secondsOff(page, request), { timeout: 20_000 }).toBeLessThan(1)
})

test('under 15 minutes it is still red, and the lighter red on the banner', async ({ page }) => {
  endIn(1308, '10 minutes')
  await open(page, '/')
  const colour = (name: string) =>
    page.evaluate((variable) => {
      const probe = document.createElement('span')
      probe.style.color = `var(${variable})`
      document.body.append(probe)
      const value = getComputedStyle(probe).color
      probe.remove()
      return value
    }, name)
  const cardTime = card(page, porsche).locator('time')
  await expect(cardTime).toHaveText(/^\d+m \d\ds$/)
  await expect(cardTime).toHaveCSS('color', await colour('--red'))
  await expect(banner(page).locator('time')).toHaveCSS('color', await colour('--red-on-night'))
})
