import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-77: browse, the catalog, My listings, the profile, orders and the lot as docs/mockup.html draws
// them (#b-browse, #b-filter-error, #s-list, #v-profile, #b-unpaid, #s-order-unpaid, #v-lot,
// #v-unsold-result, #b-cancelled). BUG-46, BUG-233, BUG-210, BUG-82, BUG-103, BUG-211, BUG-280,
// BUG-281, BUG-282 and BUG-289. The sample's featured lot is the Porsche, lot 1308, live with four
// photos. Theo sells the scheduled bicycle, lot 1312, and the Technics, lot 1254, which Priya won.
const porsche = '1989 Porsche 911 Turbo'
const lamp = 'Paper table lamp, 1970s'
const print = 'Signed abstract screen print, 1969'
const root = new URL('../../', import.meta.url).pathname
const shots = new URL('../../.pod/screenshots/STR-77/', import.meta.url).pathname

test.use({ timezoneId: 'America/New_York' })

type Box = { x: number; y: number; width: number; height: number }

const box = async (where: Locator) => (await where.boundingBox())!

/** Whether two boxes share no pixel. */
const apart = (a: Box, b: Box) =>
  a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y

const style = (where: Locator, property: string) =>
  where.evaluate((element, name) => getComputedStyle(element).getPropertyValue(name), property)

/** A colour token from styles/tokens.css, as the browser computes it in the current setting. */
const token = (page: Page, name: string) =>
  page.evaluate((variable) => {
    const probe = document.createElement('span')
    probe.style.color = `var(${variable})`
    document.body.append(probe)
    const colour = getComputedStyle(probe).color
    probe.remove()
    return colour
  }, name)

/** The box of the text itself, which can run past the box of the element holding it. */
const textBox = (where: Locator) =>
  where.evaluate((element) => {
    const range = document.createRange()
    range.selectNodeContents(element)
    const { x, y, width, height } = range.getBoundingClientRect()
    return { x, y, width, height }
  })

/** How many lines the text takes: its words only, not an icon beside them. */
const lines = (where: Locator) =>
  where.evaluate((element) => {
    const tops = new Set<number>()
    const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT)
    for (let text = walker.nextNode(); text; text = walker.nextNode()) {
      const range = document.createRange()
      range.selectNodeContents(text)
      for (const rect of range.getClientRects()) if (rect.width > 0) tops.add(Math.round(rect.bottom))
    }
    return tops.size
  })

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function shoot(page: Page, name: string) {
  const { width, height } = page.viewportSize()!
  const size = width === 1280 ? 'desktop' : width === 390 ? 'phone' : height === 900 ? `${width}` : `${width}x${height}`
  await page.screenshot({ path: `${shots}after-${name}-${size}.png` })
}

/** Runs a statement on the tests' own database, and gives the first value of its first row. */
function sql(statement: string) {
  return execFileSync(
    'uv',
    [
      'run',
      '--quiet',
      '--directory',
      '../api',
      'python',
      '-c',
      'import os, psycopg, sys\nfound = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\nrow = found.fetchone() if found.description else None\nprint(row[0] if row else "")',
      statement,
    ],
    { encoding: 'utf8' },
  ).trim()
}

/** An admin removes lot 1302, as Remove listing does. */
function removeAsAdmin() {
  execFileSync('bin/sample-admin', { cwd: root })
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
from app.admin import listings
from app.db.engine import make_engine, make_sessions
from app.db.models import Listing, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        admin = await db.scalar(select(User.id).where(User.email == 'admin@example.com'))
        listing = await db.scalar(select(Listing).where(Listing.lot_number == 1302))
        await listings.remove(db, admin, listing.id, 'Not as described.')
    await engine.dispose()

asyncio.run(main())
`,
  ])
}

/** Light and dark, each checked. */
async function checkBoth(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    await checkScreen(page)
  }
  await page.emulateMedia({ colorScheme: 'light' })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

// BUG-46
test('the confirmed message sits 26 pixels below the header at 1280 and 16 at 390', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const [width, gap] of [
    [1280, 26],
    [390, 16],
  ]) {
    await page.setViewportSize({ width, height: 900 })
    // Where the emailed link leads once it has confirmed the address.
    await open(page, '/?email=confirmed')
    const message = page.getByRole('main').getByRole('status').filter({ hasText: 'Your email is confirmed.' })
    await expect(message).toHaveText('Your email is confirmed. You can bid and sell.')
    await shoot(page, 'confirmed')
    const header = await box(page.getByRole('banner'))
    const said = await box(message)
    expect(Math.round(said.y - (header.y + header.height)), `${width}`).toBe(gap)
    await checkBoth(page)
  }
})

// BUG-233
test('with the lowest price above the highest, the message runs under both prices', async ({ page }) => {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/')
    const filters = page.getByRole('main').getByRole('button', { name: /^Filters/ })
    await filters.click()
    const panel = page.getByRole('dialog', { name: 'Filters' })
    await expect(panel).toBeVisible()
    const lowest = panel.getByLabel('Lowest price')
    const highest = panel.getByLabel('Highest price')
    await lowest.fill('$3,000')
    await highest.fill('$2,600')
    await highest.press('Enter')
    const message = panel.getByText('Enter a lowest price below the highest.')
    await expect(message).toBeVisible()
    await shoot(page, 'filter-error')
    // Still the lowest price's own message.
    await expect(lowest).toHaveAttribute('aria-invalid', 'true')
    await expect(lowest).toHaveAccessibleDescription('Enter a lowest price below the highest.')
    const [low, high, said] = [await box(lowest), await box(highest), await box(message)]
    if (width === 1280) expect(Math.round(high.y), `${width}: the prices side by side`).toBe(Math.round(low.y))
    else expect(high.y, `${width}: the highest price under the lowest`).toBeGreaterThanOrEqual(low.y + low.height)
    // From under the lowest price's left edge to under the highest price's right edge.
    expect(Math.abs(said.x - low.x), `${width}: left`).toBeLessThanOrEqual(1)
    expect(Math.abs(said.x + said.width - (high.x + high.width)), `${width}: right`).toBeLessThanOrEqual(1)
    expect(said.y, `${width}: under both`).toBeGreaterThanOrEqual(Math.max(low.y + low.height, high.y + high.height))
    expect(await lines(message), `${width}: one line`).toBe(1)
    await checkBoth(page)
  }
})

const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })

/** The banner's copy column, without its padding, and each figure's text. */
async function bannerFigures(page: Page) {
  const list = banner(page).getByRole('term').first().locator('xpath=ancestor::dl')
  const copy = await list.evaluate((element) => {
    const column = element.parentElement!
    const { x, width } = column.getBoundingClientRect()
    const { paddingLeft, paddingRight } = getComputedStyle(column)
    return { left: x + parseFloat(paddingLeft), right: x + width - parseFloat(paddingRight), width }
  })
  const figures = await banner(page).getByRole('definition').all()
  return { list, copy, figures }
}

// BUG-210
test('the featured Porsche at 1200 shows its figures as b-browse draws them', async ({ page }) => {
  await page.setViewportSize({ width: 1200, height: 900 })
  await open(page, '/')
  await expect(banner(page).getByRole('heading', { name: porsche })).toBeVisible()
  await shoot(page, 'banner')
  const { copy, figures } = await bannerFigures(page)
  const whole = await box(banner(page))
  // The copy is the banner's left half, and the figures 22 pixels, side by side.
  expect(Math.round(copy.width)).toBe(Math.round(whole.width / 2))
  expect(figures).toHaveLength(2)
  const [price, left] = [await box(figures[0]), await box(figures[1])]
  for (const figure of figures) expect(await style(figure, 'font-size')).toBe('22px')
  expect(Math.round(left.y)).toBe(Math.round(price.y))
  expect(left.x).toBeGreaterThan(price.x + price.width)
  for (const figure of figures) expect((await textBox(figure)).x + (await textBox(figure)).width).toBeLessThanOrEqual(copy.right)
  await checkBoth(page)
})

test('from 671 to 960 each banner figure ends inside the copy column', async ({ page }) => {
  for (const width of [671, 768, 800, 960]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/')
    await expect(banner(page).getByRole('heading', { name: porsche })).toBeVisible()
    if (width === 671 || width === 800) await shoot(page, 'banner')
    const { copy, figures } = await bannerFigures(page)
    expect(figures, `${width}`).toHaveLength(2)
    for (const [at, figure] of figures.entries()) {
      const text = await textBox(figure)
      expect(text.x + text.width, `${width}: figure ${at + 1}'s text`).toBeLessThanOrEqual(copy.right + 0.5)
      const own = await box(figure)
      expect(own.x + own.width, `${width}: figure ${at + 1}`).toBeLessThanOrEqual(copy.right + 0.5)
      expect(await lines(figure), `${width}: figure ${at + 1} on one line`).toBe(1)
    }
    // Still side by side, with the line between them, and larger than their labels (REQ-27 AC3).
    const [price, left] = [await box(figures[0]), await box(figures[1])]
    expect(Math.round(left.y), `${width}`).toBe(Math.round(price.y))
    expect(left.x, `${width}`).toBeGreaterThan(price.x + price.width)
    const label = banner(page).getByRole('term').first()
    expect(parseFloat(await style(figures[0], 'font-size')), `${width}`).toBeGreaterThan(
      parseFloat(await style(label, 'font-size')),
    )
    await checkBoth(page)
  }
})

// BUG-82
test('on My listings the scheduled bicycle shows no bid count, and its time on one line', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'theo@example.com')
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/my-listings')
    const rows = page.getByRole('main').getByRole('listitem')
    const bike = rows.filter({ has: page.getByRole('link', { name: '1982 Masi Gran Criterium' }) })
    await expect(bike).toBeVisible()
    await shoot(page, 'my-listings')
    const terms = bike.getByText(/^\$900 · /)
    await expect(terms).toHaveText(/^\$900 · starts [A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d\d [AP]M ES?T$/)
    await expect(bike).not.toContainText('bid')
    expect(await lines(bike.locator('time')), `${width}: the time and its zone on one line`).toBe(1)
    // Other statuses keep their count.
    const leica = rows.filter({ has: page.getByRole('link', { name: 'Leica M6 Classic' }) })
    await expect(leica).toContainText(/\$[\d,]+ · 19 bids · /)
    await checkBoth(page)
  }
})

const idOf = (email: string) => sql(`SELECT id FROM users WHERE email = '${email}'`)

/** Sells a lot of Theo's to `buyer`, paid, so the sample ratings of his sales load. */
function sell(lot: number, buyer: string, paidOn: string) {
  sql(
    `WITH sold AS (UPDATE auctions SET status = 'sold', current_price_cents = 78000, bid_count = 9
       FROM listings WHERE listings.id = listing_id AND lot_number = ${lot}
       RETURNING auctions.id, listings.seller_id)
     INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
         seller_amount_cents, status, pay_by_at, paid_at)
       SELECT sold.id, ${idOf(buyer)}, seller_id, 78000, 3900, 74100, 'paid',
         timestamptz '${paidOn}' + interval '1 day', timestamptz '${paidOn}'
       FROM sold`,
  )
}

const avatar = (page: Page) => page.getByRole('main').locator('span[aria-hidden="true"]').first()

// BUG-103
test('a profile has a dark avatar with white initials, a semibold rating line and grey captions', async ({
  page,
}) => {
  sell(1309, 'maximiliana.f@example.com', '2026-11-20T17:00Z')
  sell(1310, 'priya@example.com', '2026-12-10T17:00Z')
  // The sample ratings are given on the sample sales.
  loadSampleData()
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, `/profiles/${idOf('theo@example.com')}`)
    await expect(page.getByRole('heading', { level: 1, name: 'Theo Lindqvist' })).toBeVisible()
    await shoot(page, 'profile')
    await expect(avatar(page)).toHaveText('TL')
    expect(await style(avatar(page), 'background-color')).toBe(await token(page, '--night'))
    expect(await style(avatar(page), 'color')).toBe(await token(page, '--on-night'))
    // 44 pixels round, as v-profile's .av.
    const face = await box(avatar(page))
    expect([Math.round(face.width), Math.round(face.height)], `${width}`).toEqual([44, 44])
    const rating = page.getByRole('main').getByText(/ratings?$/).first()
    await expect(rating).toContainText('Average rating')
    expect(await style(rating, 'font-weight'), `${width}`).toBe('600')
    expect(await style(rating, 'color'), `${width}`).toBe(await token(page, '--text'))
    for (const name of ['Latest comments', 'Listings']) {
      const caption = page.getByRole('heading', { level: 2, name })
      expect(await style(caption, 'font-size'), `${width}: ${name}`).toBe('14px')
      expect(await style(caption, 'color'), `${width}: ${name}`).toBe(await token(page, '--muted'))
    }
    await checkBoth(page)
  }
})

test('in the dark setting the avatar takes its colours from the tokens', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, `/profiles/${idOf('theo@example.com')}`)
    await expect(avatar(page)).toHaveText('TL')
    expect(await style(avatar(page), 'background-color')).toBe(await token(page, '--night'))
    expect(await style(avatar(page), 'color')).toBe(await token(page, '--on-night'))
    expect(await style(page.getByRole('heading', { level: 2, name: 'Listings' }), 'color')).toBe(
      await token(page, '--muted'),
    )
    await page.screenshot({ path: `${shots}after-profile-dark-${width === 1280 ? 'desktop' : 'phone'}.png` })
    await checkScreen(page)
  }
})

/** Whether each word of the name sits whole on one line. */
const wordsWhole = (heading: Locator) =>
  heading.evaluate((element) => {
    const text = element.firstChild!
    const split: string[] = []
    let at = 0
    for (const word of text.textContent!.split(' ')) {
      const range = document.createRange()
      range.setStart(text, at)
      range.setEnd(text, at + word.length)
      const tops = new Set([...range.getClientRects()].map((rect) => Math.round(rect.top)))
      if (tops.size > 1) split.push(word)
      at += word.length + 1
    }
    return split
  })

test('at 390 a long name breaks between its words, and a word only when it cannot fit a line', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 900 })
  await open(page, `/profiles/${idOf('maximiliana.f@example.com')}`)
  const name = page.getByRole('heading', { level: 1, name: 'Maximiliana Featherstonehaugh' })
  await expect(name).toBeVisible()
  await shoot(page, 'long-name')
  expect(await lines(name)).toBe(2)
  expect(await wordsWhole(name)).toEqual([])
  await checkScreen(page)

  // A name of one word, too long for a line, breaks, and nothing scrolls sideways.
  sql(`UPDATE users SET display_name = '${'W'.repeat(30)}' WHERE email = 'maximiliana.f@example.com'`)
  await open(page, `/profiles/${idOf('maximiliana.f@example.com')}`)
  const word = page.getByRole('heading', { level: 1, name: 'W'.repeat(30) })
  await expect(word).toBeVisible()
  expect(await lines(word)).toBeGreaterThan(1)
  const [heading, text] = [await box(word), await textBox(word)]
  expect(text.x + text.width).toBeLessThanOrEqual(heading.x + heading.width + 0.5)
  await checkScreen(page)
})

// BUG-211
test('tabbing through the banner shows a light outline on each control, light and dark', async ({ page }) => {
  for (const width of [1280, 390]) {
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.setViewportSize({ width, height: 900 })
      await page.emulateMedia({ colorScheme })
      await open(page, '/')
      await expect(banner(page).getByRole('heading', { name: porsche })).toBeVisible()
      const light = await token(page, '--on-night')
      const controls = [
        banner(page).getByRole('link', { name: 'View auction' }),
        banner(page).getByRole('button', { name: `Watch ${porsche}` }),
        banner(page).getByRole('button', { name: 'Previous featured auction' }),
        banner(page).getByRole('button', { name: 'Next featured auction' }),
      ]
      for (const [at, control] of controls.entries()) {
        let presses = 0
        while (!(await control.evaluate((element) => element === document.activeElement))) {
          await page.keyboard.press('Tab')
          presses += 1
          expect(presses, `${width} ${colorScheme}: control ${at + 1} reached by Tab`).toBeLessThan(60)
        }
        expect(await control.evaluate((element) => element.matches(':focus-visible'))).toBe(true)
        if (at === 0) await shoot(page, `banner-focus-${colorScheme}`)
        const name = `${width} ${colorScheme}: control ${at + 1}`
        expect(await style(control, 'outline-style'), name).toBe('solid')
        expect(parseFloat(await style(control, 'outline-width')), name).toBeGreaterThanOrEqual(2)
        expect(await style(control, 'outline-color'), name).toBe(light)
      }
    }
  }
})

const orderTag = (page: Page, words: string) => page.getByRole('main').getByText(words, { exact: true })

// BUG-280
test('the buyer’s and the seller’s Unpaid tags show the word only; Paid and Awaiting payment keep their icons', async ({
  browser,
  baseURL,
}) => {
  const people = []
  for (const email of ['priya@example.com', 'theo@example.com']) {
    const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
    await signIn(context, baseURL!, email)
    people.push({ email, page: await context.newPage() })
  }
  const order = `/orders/${sql(
    'SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id' +
      ' JOIN listings ON listings.id = listing_id WHERE lot_number = 1254',
  )}`
  for (const { page } of people) {
    await open(page, order)
    await expect(orderTag(page, 'Awaiting payment').locator('svg')).toHaveCount(1)
  }
  sql("UPDATE orders SET status = 'paid', paid_at = '2026-12-20T00:30Z'")
  for (const { page } of people) {
    await open(page, order)
    await expect(orderTag(page, 'Paid').locator('svg')).toHaveCount(1)
  }
  sql("UPDATE orders SET status = 'unpaid', paid_at = NULL")
  for (const { email, page } of people) {
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 })
      await open(page, order)
      const tag = orderTag(page, 'Unpaid')
      await expect(tag).toBeVisible()
      await shoot(page, email.startsWith('priya') ? 'buyer-unpaid' : 'seller-unpaid')
      await expect(tag.locator('svg')).toHaveCount(0)
      await checkBoth(page)
    }
    await page.context().close()
  }
})

const lotDialog = (page: Page, title: string) => page.getByRole('dialog', { name: title })

// BUG-281
test('a lot with four photos shows "1 of 4" clear of every control on small phones, bid form open', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const [width, height] of [
    [320, 568],
    [360, 640],
    [375, 667],
  ]) {
    const size = `${width}×${height}`
    await page.setViewportSize({ width, height })
    await open(page, '/lots/1308')
    const lot = lotDialog(page, porsche)
    await expect(lot.getByRole('button', { name: 'Review bid' })).toBeVisible()
    await shoot(page, 'photo-place')
    const photo = await box(lot.getByRole('img', { name: /photo 1 of 4/ }))
    // The place shows: hidden, the check fails.
    const place = lot.getByText('1 of 4', { exact: true })
    await expect(place, size).toBeVisible()
    const controls = [
      ['Watch', lot.getByRole('button', { name: /^(Watch|Stop watching) / })],
      ['Close', page.getByRole('button', { name: 'Close', exact: true })],
      ['Zoom', lot.getByRole('button', { name: 'Zoom photo', exact: true })],
      ['Previous', lot.getByRole('button', { name: 'Previous photo', exact: true })],
      ['Next', lot.getByRole('button', { name: 'Next photo', exact: true })],
      ['place', place],
    ] as const
    const boxes = []
    for (const [name, control] of controls) {
      await expect(control, `${size}: ${name}`).toBeVisible()
      const found = await box(control)
      if (name !== 'Watch' && name !== 'Close') {
        // On the photo, whole.
        expect(found.x, `${size}: ${name}`).toBeGreaterThanOrEqual(photo.x)
        expect(found.x + found.width, `${size}: ${name}`).toBeLessThanOrEqual(photo.x + photo.width + 0.5)
        expect(found.y, `${size}: ${name}`).toBeGreaterThanOrEqual(photo.y)
        expect(found.y + found.height, `${size}: ${name}`).toBeLessThanOrEqual(photo.y + photo.height + 0.5)
      }
      boxes.push({ name, ...found })
    }
    const overlaps = []
    for (const [at, a] of boxes.entries()) {
      for (const b of boxes.slice(at + 1)) if (!apart(a, b)) overlaps.push(`${a.name} overlaps ${b.name}`)
    }
    expect(overlaps, size).toEqual([])
    // The place reads whole, on one line.
    expect(await lines(place), size).toBe(1)
    await checkScreen(page)
  }
})

/** The closed lamp's price and its closing day, each the large figure of its pair. */
const closedFigures = (lot: Locator) => [
  lot.getByRole('definition').filter({ hasText: /^\$45$/ }),
  lot.getByRole('definition').locator('time > span').first(),
]

// BUG-282
test('a closed lot shows both figures at 24 pixels at 670 and below, and 32 at 1280', async ({ page }) => {
  for (const [width, size] of [
    [670, '24px'],
    [600, '24px'],
    [390, '24px'],
    [1280, '32px'],
  ] as const) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/lots/1249')
    const lot = lotDialog(page, lamp)
    const [price, day] = closedFigures(lot)
    await expect(price, `${width}`).toBeVisible()
    await expect(day, `${width}`).toBeVisible()
    if (width === 390 || width === 1280) await shoot(page, 'closed-figures')
    expect(await style(price, 'font-size'), `${width}: price`).toBe(size)
    expect(await style(day, 'font-size'), `${width}: closed day`).toBe(size)
    await checkScreen(page)
  }
})

const logEntries = (where: Locator) => where.getByRole('list', { name: 'Bid log' }).getByRole('listitem')

// BUG-289
test('lot 1302, removed by an admin, reads “Cancelled · Removed by an admin” on one line', async ({ page }) => {
  removeAsAdmin()
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/lots/1302')
    const lot = lotDialog(page, print)
    const [cancelled, bid] = [logEntries(lot).first(), logEntries(lot).nth(1)]
    const what = cancelled.getByText('Cancelled · Removed by an admin', { exact: true })
    await expect(what).toBeVisible()
    await shoot(page, 'cancelled-log')
    expect(await lines(what), `${width}`).toBe(1)
    // The entry's code is where the bid's is: on the left, under what happened (BUG-4).
    const code = cancelled.getByText(/^[0-9a-f]{12}$/)
    const bidCode = bid.getByText(/^\d+-[0-9a-f]{12}$/)
    const [entry, said, at, other] = [await box(cancelled), await box(what), await box(code), await box(bidCode)]
    expect(Math.abs(at.x - other.x), `${width}: the code's left`).toBeLessThanOrEqual(1)
    expect(Math.abs(at.x - entry.x), `${width}: at the entry's left`).toBeLessThanOrEqual(1)
    expect(at.y, `${width}: under what happened`).toBeGreaterThanOrEqual(said.y + said.height)
    // And its time on the same line, at the right.
    const time = cancelled.locator('time')
    const when = await box(time)
    expect(Math.abs(when.y + when.height / 2 - (at.y + at.height / 2)), `${width}: the time`).toBeLessThanOrEqual(2)
    expect(Math.abs(when.x + when.width - (entry.x + entry.width)), `${width}: the time at the right`).toBeLessThanOrEqual(1)
    await checkScreen(page)
  }
})
