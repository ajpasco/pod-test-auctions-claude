import { execFileSync } from 'node:child_process'
import { createServer, request as send, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { type APIRequestContext, expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { FrontEnd, port } from './support/front-end.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const couldNotLoad = "We couldn't load auctions. Try again."

const cards = (page: Page) => page.getByRole('main').getByRole('article')
const pager = (page: Page) => page.getByRole('navigation', { name: 'Pages' })
const placeholder = (page: Page) => page.getByRole('group', { name: 'Loading auctions' })
const tryAgain = (page: Page) => page.getByRole('main').getByRole('button', { name: 'Try again' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], { cwd: '../api' })
}

/** Adds live lots numbered from 3001, which end after the sample ones, with the Leica's photo. */
function addLots(count: number, first = 1) {
  sql(
    'WITH lots AS (INSERT INTO listings (seller_id, lot_number, title, description, category, ' +
      'location, starting_price_cents, length_days, status, published_at) ' +
      "SELECT seller_id, 3000 + n, 'Extra lot ' || n, description, category, location, " +
      "starting_price_cents, length_days, 'published', now() FROM listings, " +
      `generate_series(${first}, ${first + count - 1}) n WHERE lot_number = 1268 RETURNING id, lot_number), ` +
      'photos AS (INSERT INTO listing_photos (listing_id, position, upload_key, small_key, ' +
      "medium_key, large_key, checked_at) SELECT lots.id, 1, 'uploads/extra-' || lots.id, " +
      'small_key, medium_key, large_key, now() FROM lots, listing_photos JOIN listings leica ' +
      'ON leica.id = listing_id WHERE leica.lot_number = 1268) ' +
      'INSERT INTO auctions (listing_id, status, starts_at, ends_at, current_price_cents) ' +
      "SELECT id, 'live', now(), now() + interval '6 days' + lot_number * interval '1 second', " +
      '10000 FROM lots',
  )
}

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1440, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

/** Stands between a front end and the API. A test can stop its answers, or hold them. */
class Gate {
  /** Which paths get no answer. */
  fails: (path: string) => boolean = () => false
  /** What the catalog's answer waits for. */
  hold: Promise<void> = Promise.resolve()
  /** How many calls got no answer. */
  failed = 0
  private server: Server

  constructor() {
    this.server = createServer(async (request, response) => {
      const path = request.url ?? ''
      if (this.fails(path)) {
        this.failed++
        return void request.socket.destroy()
      }
      if (path.startsWith('/api/lots')) await this.hold
      const { method, headers } = request
      const onward = send({ port: process.env.API_PORT, path, method, headers }, (answer) => {
        response.writeHead(answer.statusCode!, answer.headers)
        answer.pipe(response)
      })
      onward.on('error', () => response.destroy())
      request.pipe(onward)
    })
  }

  async start() {
    await new Promise<void>((resolve) => this.server.listen(0, '127.0.0.1', resolve))
    return `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`
  }

  stop() {
    this.server.closeAllConnections()
    this.server.close()
  }
}

/** A front end of its own, behind a gate. */
async function withGate(run: (gate: Gate, url: string) => Promise<void>) {
  const gate = new Gate()
  const frontEnd = new FrontEnd(port(5), { API_INTERNAL_URL: await gate.start() })
  try {
    await frontEnd.ready()
    await run(gate, frontEnd.url)
  } finally {
    await frontEnd.stop()
    gate.stop()
  }
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('anyone sees the live auctions, ending soonest first', async ({ page, context, baseURL }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Live auctions')
  await expect(page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Auctions', exact: true }))
    .toHaveAttribute('aria-current', 'page')
  await expect(cards(page).getByRole('heading')).toHaveText([
    '1971 Rolex Submariner 1680',
    'Eames lounge chair and ottoman',
    '1989 Porsche 911 Turbo',
    'Leica M6 Classic',
    '1964 Gibson ES-335',
    'Hasselblad 500C/M',
    '1958 Hans Wegner Papa Bear chair and ottoman in the original wool',
    'Omega Speedmaster Professional',
    'Braun T3 pocket radio',
    '1974 Colnago Super road bike',
    'Noguchi Akari floor lamp',
    'Signed abstract screen print, 1969',
  ])
  await expect(pager(page)).toHaveCount(0)

  const first = cards(page).first()
  await expect(first).toContainText('$14,200')
  await expect(first).toContainText('31 bids')
  for (const photo of await cards(page).getByRole('img').all()) {
    await photo.scrollIntoViewIfNeeded()
    await expect.poll(() => photo.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0)
  }
  const time = first.locator('time')
  await expect(time).toHaveText(/^1[12]m \d\ds$/)
  const before = await time.textContent()
  await expect(time).not.toHaveText(before!)
  await checkScreens(page)

  sql("UPDATE auctions SET bid_count = 1 WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1304)")
  await signIn(context, baseURL!, 'priya@example.com')
  await page.reload()
  await expect(cards(page)).toHaveCount(12)
  await expect(first).toContainText(/1 bid$/)
})

test('the catalog has 4, 3 or 2 columns, and never scrolls sideways', async ({ page }) => {
  await page.goto('/')
  await expect(cards(page)).toHaveCount(12)
  for (const [width, columns] of [[1440, 4], [961, 4], [960, 3], [768, 3], [741, 3], [740, 2], [390, 2]]) {
    await page.setViewportSize({ width, height: 800 })
    const boxes = await Promise.all((await cards(page).all()).map((card) => card.boundingBox()))
    expect(boxes.filter((box) => box!.y === boxes[0]!.y), `at ${width}`).toHaveLength(columns)
    await checkScreen(page)
  }
})

test('there are 24 lots to a page, with previous and next', async ({ page }) => {
  addLots(12)
  await page.goto('/')
  await expect(cards(page)).toHaveCount(24)
  await expect(pager(page)).toHaveCount(0)

  addLots(1, 13)
  await page.reload()
  await expect(cards(page)).toHaveCount(24)
  await expect(pager(page)).toContainText('Page 1 of 2')
  await expect(pager(page).getByRole('button', { name: 'Previous' })).toBeDisabled()
  await checkScreens(page)
  await pager(page).getByRole('link', { name: 'Next' }).click()
  await expect(pager(page)).toContainText('Page 2 of 2')
  await expect(cards(page).getByRole('heading')).toHaveText(['Extra lot 13'])
  await expect(cards(page)).toContainText(' 0 bids')
  await expect(pager(page).getByRole('button', { name: 'Next' })).toBeDisabled()
  await checkScreens(page)
  await pager(page).getByRole('link', { name: 'Previous' }).click()
  await expect(pager(page)).toContainText('Page 1 of 2')
  await expect(cards(page)).toHaveCount(24)

  for (const [asked, shown] of [['3', 2], ['99999999', 2], ['0', 1], ['-1', 1], ['x', 1], ['', 1], ['1&page=2', 1]]) {
    expect((await page.goto(`/?page=${asked}`))?.status()).toBe(200)
    await expect(pager(page), `page=${asked}`).toContainText(`Page ${shown} of 2`)
  }
})

test('with no live auctions the page says so', async ({ page }) => {
  sql("UPDATE auctions SET status = 'cancelled'")
  await page.goto('/')
  await expect(page.getByRole('main')).toContainText('No live auctions right now.')
  await expect(cards(page)).toHaveCount(0)
  await checkScreens(page)
})

/** How far the first card's countdown is from the server's time left, in seconds. */
async function secondsOff(page: Page, request: APIRequestContext) {
  const sent = Date.now()
  const { now, lots } = await (await request.get('/api/lots')).json()
  const serverIsAhead = Date.parse(now) - (sent + Date.now()) / 2
  const asked = Date.now()
  const text = (await cards(page).first().locator('time').textContent())!
  const left = (Date.parse(lots[0].ends_at) - (asked + Date.now()) / 2 - serverIsAhead) / 1000
  const [, minutes, seconds] = /^(\d+)m (\d\d)s$/.exec(text)!
  // The countdown drops the part of a second, so the middle of the one it shows is compared.
  return Math.abs(Number(minutes) * 60 + Number(seconds) + 0.5 - left)
}

for (const [name, minutes] of [['right', 0], ['3 minutes fast', 3], ['3 minutes slow', -3]] as const) {
  test(`the countdown follows the server when the device's clock is ${name}`, async ({ page, request }) => {
    await page.clock.install({ time: Date.now() + minutes * 60_000 })
    await page.goto('/')
    await expect.poll(() => secondsOff(page, request)).toBeLessThan(1)
    // And it keeps to it, through a visit to another page and back.
    await page.waitForTimeout(2500)
    expect(await secondsOff(page, request)).toBeLessThan(1)
    await page.getByRole('banner').getByRole('link', { name: 'Sign in' }).click()
    await expect(page).toHaveURL('/sign-in')
    await page.waitForTimeout(2500)
    await page.goBack()
    await expect(cards(page)).toHaveCount(12)
    await expect.poll(() => secondsOff(page, request)).toBeLessThan(1)
  })
}

test('a page that took long to load does not put the countdown off', async ({ page, request }) => {
  await page.route('/', async (route) => {
    const response = await route.fetch()
    await new Promise((resolve) => setTimeout(resolve, 4000))
    await route.fulfill({ response })
  })
  await page.goto('/')
  await expect.poll(() => secondsOff(page, request)).toBeLessThan(1)
})

test('placeholder cards show until the auctions are there', async ({ page }) => {
  await withGate(async (gate, url) => {
    let letGo = () => {}
    gate.hold = new Promise((resolve) => (letGo = resolve))
    await page.goto(url, { waitUntil: 'commit' })
    await expect(placeholder(page)).toBeVisible()
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Live auctions')
    await checkScreens(page)
    letGo()
    await expect(cards(page)).toHaveCount(12)
    await expect(placeholder(page)).toHaveCount(0)
  })
})

for (const [what, fails] of [
  ['the whole API', () => true],
  ['only the catalog', (path: string) => path.startsWith('/api/lots')],
] as const) {
  test(`when ${what} is down the page says so, and Try again loads it`, async ({ page }) => {
    await withGate(async (gate, url) => {
      gate.fails = fails
      await page.goto(url)
      await expect(page.getByRole('main')).toContainText(couldNotLoad)
      await checkScreens(page)

      // Still down.
      const before = gate.failed
      await tryAgain(page).click()
      await expect.poll(() => gate.failed).toBeGreaterThan(before)
      await expect(page.getByRole('main')).toContainText(couldNotLoad)
      gate.fails = () => false
      await tryAgain(page).click()
      await expect(cards(page)).toHaveCount(12)
      await expect(page.getByText(couldNotLoad)).toHaveCount(0)
    })
  })
}

test('a title of 80 characters keeps the shape of its card', async ({ page }) => {
  for (const title of ['W'.repeat(80), 'Rosewood lounge chair '.repeat(4).slice(0, 80)]) {
    sql(`UPDATE listings SET title = '${title}' WHERE lot_number = 1304`)
    await page.goto('/')
    for (const width of [1440, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      const [long, next] = [cards(page).nth(0), cards(page).nth(1)]
      await expect(long).toContainText(title.trim())
      const [box, other] = [(await long.boundingBox())!, (await next.boundingBox())!]
      expect(Math.abs(box.width - other.width)).toBeLessThan(0.1)
      const photo = (await long.getByRole('img').boundingBox())!
      expect(photo.width / photo.height).toBeCloseTo(4 / 3, 1)
      const isInside = await long.evaluate((card) =>
        [...card.querySelectorAll('*')].every((part) => part.scrollWidth <= card.clientWidth + 1),
      )
      expect(isInside).toBe(true)
      await checkScreen(page)
    }
  }
})

// STR-67: a card's heart is a white circle about 36 pixels across, 13 in from the photo's corner,
// with a 44-pixel target (REQ-28 AC8).
test("a card's heart is a 36-pixel circle 13 pixels in, with a 44-pixel target, and does not open the lot", async ({ page }) => {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await page.goto('/')
    const card = cards(page).first()
    const heart = card.getByRole('button', { name: /^Watch / })
    const [photo, target] = [(await card.getByRole('img').boundingBox())!, (await heart.boundingBox())!]
    expect(target.width, `at ${width}`).toBeGreaterThanOrEqual(44)
    expect(target.height, `at ${width}`).toBeGreaterThanOrEqual(44)
    const circle = await heart.evaluate((button) => {
      const box = button.getBoundingClientRect()
      const drawn = getComputedStyle(button, '::before')
      const inset = parseFloat(drawn.top)
      return {
        size: parseFloat(drawn.width),
        right: box.right - inset,
        top: box.top + inset,
        colour: drawn.backgroundColor,
        radius: drawn.borderRadius,
        background: getComputedStyle(button).backgroundColor,
      }
    })
    expect(circle.size, `at ${width}`).toBeGreaterThan(34)
    expect(circle.size, `at ${width}`).toBeLessThan(38)
    expect(photo.x + photo.width - circle.right, `at ${width}`).toBeCloseTo(13, -0.5)
    expect(circle.top - photo.y, `at ${width}`).toBeCloseTo(13, -0.5)
    expect(circle.colour, `at ${width}`).toBe('rgb(255, 255, 255)')
    expect(circle.radius, `at ${width}`).toBe('50%')
    expect(circle.background, `at ${width}`).toBe('rgba(0, 0, 0, 0)')
    // A visitor is asked to sign in, and the lot does not open.
    await heart.click()
    await expect(page.getByRole('dialog', { name: 'Sign in to watch' })).toBeVisible()
    await expect(page).toHaveURL(/\/$/)
  }
})

// BUG-155: after the other tab signs out, the next heart selected asks the next person to sign in.
test('after another tab signs out, a heart on a visitor page asks to sign in', async ({ page, context, baseURL }) => {
  const hasselblad = 'Hasselblad 500C/M'
  const heart = () => cards(page).filter({ hasText: hasselblad }).getByRole('button', { name: `Watch ${hasselblad}` })
  await page.goto('/')
  await page.waitForLoadState('networkidle')
  // Priya signs in in tab 2, and selects a heart in tab 1, which is out of date.
  await signIn(context, baseURL!, 'priya@example.com')
  const other = await context.newPage()
  await other.goto('/')
  await heart().click()
  await expect(cards(page).filter({ hasText: hasselblad }).getByRole('alert')).toBeVisible()
  // She signs out in tab 2. The next person selects the heart in tab 1, without a reload.
  await context.clearCookies()
  await other.close()
  await heart().click()
  await expect(page.getByRole('dialog', { name: 'Sign in to watch' })).toBeVisible()
})
