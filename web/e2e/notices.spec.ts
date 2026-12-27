import { execFileSync } from 'node:child_process'
import { type BrowserContext, expect, type Locator, type Page, test } from '@playwright/test'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-70: the bell lists your notices (REQ-23, docs/mockup.html #b-notices and #b-notices-empty).
const shots = new URL('../../.pod/screenshots/STR-70/', import.meta.url).pathname
const api = new URL('../../api/', import.meta.url).pathname

const PRIYA = 'priya@example.com'
const THEO = 'theo@example.com'
const EAMES = 1291
const eames = 'Eames lounge chair and ottoman'

test.use({ timezoneId: 'America/New_York' })

const code = `
import json, os, sys, psycopg
with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
    cursor = db.execute(sys.argv[1])
    print(json.dumps(cursor.fetchall() if cursor.description else [], default=str))
`

/** Runs one statement in the tests' database and gives its rows. */
function sql(statement: string): unknown[][] {
  return JSON.parse(execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], { cwd: api, encoding: 'utf8' }))
}

const user = (email: string) => `(SELECT id FROM users WHERE email = '${email}')`
const auctionOf = (lot: number) =>
  `(SELECT a.id FROM auctions a JOIN listings l ON l.id = a.listing_id WHERE l.lot_number = ${lot})`

/** What each kind's row is about: a bid, the auction or its order. */
function subjectOf(kind: string, lot: number) {
  if (kind === 'outbid') return `(SELECT min(b.id) FROM bids b WHERE b.auction_id = ${auctionOf(lot)})`
  if (kind === 'order_unpaid' || kind === 'payment_received')
    return `(SELECT o.id FROM orders o WHERE o.auction_id = ${auctionOf(lot)})`
  return auctionOf(lot)
}

/** A notice for `email`, its email already sent, as the feature that sends it writes the row. */
function addNotice(email: string, kind: string, lot: number) {
  sql(
    `INSERT INTO notifications (user_id, kind, subject_id, sent_at)
     VALUES (${user(email)}, '${kind}', ${subjectOf(kind, lot)}, now()) ON CONFLICT DO NOTHING`,
  )
}

function forget(email: string) {
  sql(`DELETE FROM notifications WHERE user_id = ${user(email)}`)
  sql(`UPDATE users SET notices_seen_id = NULL, emails_off = '{}' WHERE email = '${email}'`)
}

/** Lots with bids, and lots with orders, from the sample data. */
const lotsWithBids = () =>
  sql(
    `SELECT l.lot_number FROM listings l JOIN auctions a ON a.listing_id = l.id
     WHERE a.bid_count > 0 ORDER BY l.lot_number`,
  ).map(([lot]) => Number(lot))
const lotWithOrder = () =>
  Number(
    sql(
      `SELECT l.lot_number FROM listings l JOIN auctions a ON a.listing_id = l.id
       JOIN orders o ON o.auction_id = a.id ORDER BY l.lot_number LIMIT 1`,
    )[0][0],
  )

const header = (page: Page) => page.getByRole('banner')
const bell = (page: Page) => header(page).getByRole('button', { name: /^Notifications/ })
const panel = (page: Page) => page.getByRole('dialog', { name: 'Notifications' })
const account = (page: Page) => header(page).getByRole('button', { name: /^Profile menu/ })
const box = async (where: Locator) => (await where.boundingBox())!

async function open(page: Page, width: number, path = '/') {
  await page.setViewportSize({ width, height: 800 })
  await page.goto(path)
  await page.waitForLoadState('networkidle')
}

async function as(context: BrowserContext, baseURL: string, email: string) {
  await signIn(context, baseURL, email)
}

/** The tab is hidden, then shown and focused again. */
async function refocus(page: Page) {
  await page.evaluate(() => {
    const set = (state: string) => Object.defineProperty(document, 'visibilityState', { value: state, configurable: true })
    set('hidden')
    document.dispatchEvent(new Event('visibilitychange'))
    set('visible')
    document.dispatchEvent(new Event('visibilitychange'))
    window.dispatchEvent(new Event('focus'))
  })
}

test.beforeAll(() => {
  loadSampleData()
  execFileSync('../bin/sample-admin')
})

test.beforeEach(() => {
  for (const email of [PRIYA, THEO, 'admin@example.com']) forget(email)
})

test('the bell sits between search and the account button, and before it where there is no search', async ({
  page,
  context,
  baseURL,
}) => {
  await as(context, baseURL!, PRIYA)
  for (const width of [1280, 390]) {
    await open(page, width)
    const [ring, person] = [await box(bell(page)), await box(account(page))]
    const search =
      width > 740
        ? await box(header(page).getByRole('searchbox'))
        : await box(header(page).getByRole('button', { name: 'Search', exact: true }))
    expect(ring.x, `at ${width}`).toBeGreaterThanOrEqual(search.x + search.width)
    expect(ring.x + ring.width, `at ${width}`).toBeLessThanOrEqual(person.x)
    await expect(bell(page)).toHaveAccessibleName('Notifications')
    await page.screenshot({ path: `${shots}after-header-${width}.png` })
  }

  await context.clearCookies()
  await as(context, baseURL!, 'admin@example.com')
  for (const width of [1280, 390]) {
    await open(page, width, '/admin/invites')
    const [ring, person] = [await box(bell(page)), await box(account(page))]
    expect(person.x - (ring.x + ring.width), `at ${width}`).toBeCloseTo(8, 0)
    await checkScreen(page)
  }
})

test('a visitor sees no bell', async ({ page }) => {
  await open(page, 1280)
  await expect(header(page).getByRole('link', { name: 'Sign in' })).toBeVisible()
  await expect(bell(page)).toHaveCount(0)
})

test('an unseen outbid notice shows a red dot, and opening the panel lists it and takes the dot away', async ({
  page,
  context,
  baseURL,
}) => {
  await as(context, baseURL!, PRIYA)
  addNotice(PRIYA, 'outbid', EAMES)
  await open(page, 1280)
  await expect(bell(page)).toHaveAccessibleName('Notifications, new')
  const dot = bell(page).locator('[data-dot]')
  await expect(dot).toBeVisible()
  expect(await dot.evaluate((element) => getComputedStyle(element).backgroundColor)).not.toBe('rgba(0, 0, 0, 0)')

  await bell(page).click()
  const notice = panel(page).getByRole('link')
  await expect(notice).toHaveCount(1)
  await expect(notice).toContainText(eames)
  await expect(notice).toContainText(/outbid/i)
  await expect(notice.locator('time')).toHaveText(/^[A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d{2} [AP]M E[SD]T$/)
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  await expect(dot).toHaveCount(0)
  await checkScreen(page)
  await page.screenshot({ path: `${shots}after-desktop.png` })

  await page.reload()
  await expect(bell(page)).toHaveAccessibleName('Notifications')
})

test('selecting a notice opens its lot', async ({ page, context, baseURL }) => {
  await as(context, baseURL!, PRIYA)
  addNotice(PRIYA, 'ending_soon', EAMES)
  await open(page, 1280)
  await bell(page).click()
  await panel(page).getByRole('link', { name: new RegExp(eames) }).click()
  await expect(page).toHaveURL(new RegExp(`/lots/${EAMES}$`))
  await expect(page.getByRole('dialog', { name: eames }).getByRole('heading', { name: eames })).toBeVisible()
  await expect(panel(page)).toHaveCount(0)
})

test('a notice that arrives after the panel opened stays new', async ({ page, context, baseURL }) => {
  await as(context, baseURL!, PRIYA)
  addNotice(PRIYA, 'ending_soon', EAMES)
  await open(page, 1280)
  await bell(page).click()
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  await page.keyboard.press('Escape')
  addNotice(PRIYA, 'lost', EAMES)
  await refocus(page)
  await expect(bell(page)).toHaveAccessibleName('Notifications, new')
})

test('25 unseen notices: the 20 newest show, and opening marks all 25 as seen', async ({
  page,
  context,
  baseURL,
}) => {
  await as(context, baseURL!, PRIYA)
  const lots = lotsWithBids().slice(0, 5)
  expect(lots).toHaveLength(5)
  for (const lot of lots) for (const kind of ['ending_soon', 'won', 'lost', 'sold', 'unsold']) addNotice(PRIYA, kind, lot)
  const newest = sql(`SELECT id FROM notifications WHERE user_id = ${user(PRIYA)} ORDER BY id DESC LIMIT 20`)
  expect(newest).toHaveLength(20)

  await open(page, 1280)
  await bell(page).click()
  await expect(panel(page).getByRole('link')).toHaveCount(20)
  // Newest first: the last row written, the fifth lot's unsold notice, comes first.
  await expect(panel(page).getByRole('link').first()).toContainText(/didn’t sell/)
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  await page.reload()
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  const [[seen]] = sql(`SELECT notices_seen_id FROM users WHERE email = '${PRIYA}'`)
  expect(Number(seen)).toBe(Number(newest[0][0]))
})

test('the notice shows with its email turned off', async ({ page, context, baseURL }) => {
  await as(context, baseURL!, PRIYA)
  sql(`UPDATE users SET emails_off = '{outbid}' WHERE email = '${PRIYA}'`)
  addNotice(PRIYA, 'outbid', EAMES)
  await open(page, 1280)
  await expect(bell(page)).toHaveAccessibleName('Notifications, new')
  await bell(page).click()
  await expect(panel(page).getByRole('link')).toContainText(/outbid/i)
})

test('confirmation and reset emails are never listed and leave the dot off', async ({ page, context, baseURL }) => {
  await as(context, baseURL!, PRIYA)
  for (const kind of ['confirm_email', 'password_reset']) {
    sql(`INSERT INTO notifications (user_id, kind, subject_id, sent_at) VALUES (${user(PRIYA)}, '${kind}', 1, now())`)
  }
  await open(page, 1280)
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  await bell(page).click()
  await expect(panel(page)).toContainText('No notices yet.')
  await expect(panel(page).getByRole('link')).toHaveCount(0)
})

test('each kind of auction event is listed', async ({ page, context, baseURL }) => {
  await as(context, baseURL!, PRIYA)
  const kinds = ['outbid', 'ending_soon', 'won', 'lost', 'sold', 'unsold', 'listing_removed']
  for (const kind of kinds) addNotice(PRIYA, kind, EAMES)
  const ordered = lotWithOrder()
  for (const kind of ['order_unpaid', 'payment_received']) addNotice(PRIYA, kind, ordered)
  await open(page, 1280)
  await bell(page).click()
  const links = panel(page).getByRole('link')
  await expect(links).toHaveCount(9)
  for (const words of [/outbid/i, /ends within the hour/, /You won/, /didn’t win/, /sold\./, /didn’t sell/, /cancelled/, /wasn’t paid for/, /Payment received/]) {
    await expect(links.filter({ hasText: words })).toHaveCount(1)
  }
})

test('with no notices the panel reads "No notices yet."', async ({ page, context, baseURL }) => {
  await as(context, baseURL!, PRIYA)
  for (const scheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme: scheme })
    await open(page, 1280)
    await bell(page).click()
    await expect(panel(page)).toContainText('No notices yet.')
    await checkScreen(page)
    if (scheme === 'light') await page.screenshot({ path: `${shots}after-empty-desktop.png` })
  }
})

test('from 741 pixels the panel hangs from the bell and scrolls; at 740 and below it is full width', async ({
  page,
  context,
  baseURL,
}) => {
  await as(context, baseURL!, PRIYA)
  for (const lot of lotsWithBids().slice(0, 4)) for (const kind of ['ending_soon', 'won', 'lost', 'sold', 'unsold']) addNotice(PRIYA, kind, lot)

  for (const width of [1200, 741]) {
    await open(page, width)
    await bell(page).click()
    const [ring, shown] = [await box(bell(page)), await box(panel(page))]
    expect(shown.y, `at ${width}`).toBeGreaterThanOrEqual(ring.y + ring.height)
    expect(shown.y - (ring.y + ring.height), `at ${width}`).toBeLessThanOrEqual(16)
    expect(shown.x, `at ${width}`).toBeLessThan(ring.x + ring.width)
    expect(shown.x + shown.width, `at ${width}`).toBeGreaterThan(ring.x)
    expect(shown.width, `at ${width}`).toBeLessThan(width)
    expect(shown.height, `at ${width}`).toBeLessThanOrEqual(480)
    const scrolls = await panel(page).evaluate(
      (element) => element.scrollHeight > element.clientHeight && getComputedStyle(element).overflowY === 'auto',
    )
    expect(scrolls, `at ${width}`).toBe(true)
    await checkScreen(page)
  }

  for (const width of [740, 390]) {
    for (const scheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme: scheme })
      await open(page, width)
      await bell(page).click()
      const [top, shown] = [await box(header(page)), await box(panel(page))]
      expect(shown.x, `at ${width}`).toBe(0)
      expect(shown.width, `at ${width}`).toBe(width)
      expect(Math.abs(shown.y - (top.y + top.height)), `at ${width}`).toBeLessThanOrEqual(1)
      await checkScreen(page)
      if (width === 390 && scheme === 'light') await page.screenshot({ path: `${shots}after-phone.png` })
    }
  }
})

test('Escape closes the panel and puts focus back on the bell', async ({ page, context, baseURL }) => {
  await as(context, baseURL!, PRIYA)
  addNotice(PRIYA, 'won', EAMES)
  await open(page, 1280)
  await bell(page).click()
  await expect(panel(page)).toBeVisible()
  await panel(page).getByRole('link').focus()
  await page.keyboard.press('Escape')
  await expect(panel(page)).toHaveCount(0)
  await expect(bell(page)).toBeFocused()
  await expect(bell(page)).toHaveAttribute('aria-expanded', 'false')
})

test("a seller's sold notice shows when the tab regains focus", async ({ page, context, baseURL }) => {
  await as(context, baseURL!, THEO)
  await open(page, 1280)
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  addNotice(THEO, 'sold', EAMES)
  await refocus(page)
  await expect(bell(page)).toHaveAccessibleName('Notifications, new')
})

test("a seller's sold notice shows within a minute with the tab left alone", async ({ page, context, baseURL }) => {
  await as(context, baseURL!, THEO)
  await page.clock.install()
  await open(page, 1280)
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  addNotice(THEO, 'sold', EAMES)
  await page.clock.runFor(61_000)
  await expect(bell(page)).toHaveAccessibleName('Notifications, new')
})
