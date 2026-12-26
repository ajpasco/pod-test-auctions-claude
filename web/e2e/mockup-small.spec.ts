import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { createServer, request as send, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { expect, type Locator, type Page, request, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { FrontEnd, port } from './support/front-end.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-79: seven small differences from docs/mockup.html. BUG-286 and BUG-288 (#b-lot), BUG-291
// (#a-remove, #a-suspend, #a-restore, #a-rating-remove), BUG-295 (#v-receipt), BUG-296
// (#v-confirm-expired), BUG-305 (#b-browse) and BUG-307 (the Filters panel's focus check).
const porsche = '1989 Porsche 911 Turbo'
const root = new URL('../../', import.meta.url).pathname
const shots = new URL('../../.pod/screenshots/STR-79/', import.meta.url).pathname
// QA and the builder take "before" pictures with SHOTS=before.
const stage = process.env.SHOTS ?? 'after'

// Headless browsers hide scrollbars unless told not to.
test.use({ launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] } })

const box = async (where: Locator) => (await where.boundingBox())!

async function shoot(page: Page, name: string) {
  const { width, height } = page.viewportSize()!
  await page.screenshot({ path: `${shots}${stage}-${name}-${width}x${height}.png` })
}

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

/** Runs a statement on the tests' own database, and gives the first value of a query. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'done = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
    'print(done.fetchone()[0] if done.description else "")'
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement], {
    encoding: 'utf8',
  }).trim()
}

/** Priya places a bid well above the price, through the API, so she leads the lot. */
async function bidAsPriya(baseURL: string, lot: number) {
  const token = execFileSync('bin/sample-session', ['priya@example.com'], { cwd: root, encoding: 'utf8' }).trim()
  const api = await request.newContext({
    baseURL,
    extraHTTPHeaders: { Cookie: `lotline_session=${token}`, Origin: baseURL },
  })
  const { csrf_token } = await (await api.get('/api/session')).json()
  const { auction_id, price_cents, increment_cents } = await (await api.get(`/api/lots/${lot}`)).json()
  const answer = await api.post(`/api/auctions/${auction_id}/bids`, {
    headers: { 'X-CSRF-Token': csrf_token },
    data: { maximum_cents: price_cents + 10 * increment_cents, client_token: randomUUID() },
  })
  expect(answer.status(), await answer.text()).toBe(201)
  await api.dispose()
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

const lotDialog = (page: Page) => page.getByRole('dialog', { name: porsche })
const closeButton = (page: Page) => page.getByRole('button', { name: 'Close', exact: true })
const watch = (lot: Locator) => lot.getByRole('button', { name: /^(Watch|Stop watching) / })
const photoOf = (lot: Locator) => lot.getByRole('img', { name: /photo 1 of 4/ })

/** Whether `inner` lies wholly on `outer`, half a pixel allowed for rounding. */
function on(inner: { x: number; y: number; width: number; height: number }, outer: typeof inner) {
  return (
    inner.x >= outer.x - 0.5 &&
    inner.y >= outer.y - 0.5 &&
    inner.x + inner.width <= outer.x + outer.width + 0.5 &&
    inner.y + inner.height <= outer.y + outer.height + 0.5
  )
}

/** Whether two boxes share no pixel. */
const apart = (a: { x: number; y: number; width: number; height: number }, b: typeof a) =>
  a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y

/** The width the lot's scrolling part gives its scrollbar: 0 when none is drawn. */
const scrollbarWidth = (page: Page) =>
  page.locator('dialog').evaluate((dialog) => {
    const scroller = [...dialog.querySelectorAll('*')].find(
      (element) => getComputedStyle(element).overflowY === 'auto' && element.scrollHeight > element.clientHeight,
    ) as HTMLElement | undefined
    return scroller ? scroller.offsetWidth - scroller.clientWidth : -1
  })

test.describe('classic scrollbars drawn', () => {
  // The page's own policy refuses an added style, which only these checks need.
  test.use({ bypassCSP: true })

  async function classicScrollbars(page: Page) {
    await page.addStyleTag({
      content: '*::-webkit-scrollbar { width: 15px } *::-webkit-scrollbar-thumb { background: gray }',
    })
  }

  // BUG-286.
  for (const [width, height] of [
    [740, 700],
    [390, 700],
  ]) {
    test(`at ${width} the lot shows its scrollbar, and Close sits on the photo`, async ({ page }) => {
      await page.setViewportSize({ width, height })
      await open(page, '/lots/1308')
      await classicScrollbars(page)
      const lot = lotDialog(page)
      await expect(photoOf(lot)).toBeVisible()
      expect(await scrollbarWidth(page), 'a scrollbar takes room').toBeGreaterThan(0)
      const photo = await box(photoOf(lot))
      const close = await box(closeButton(page))
      expect(on(close, photo), `Close ${JSON.stringify(close)} on the photo ${JSON.stringify(photo)}`).toBe(true)
      // As far inside the photo's right corner as the heart is inside its left one.
      const heart = await box(watch(lot))
      expect(Math.abs(photo.x + photo.width - (close.x + close.width) - (heart.x - photo.x))).toBeLessThan(1)
      expect(Math.abs(close.y - heart.y)).toBeLessThan(1)
      await shoot(page, 'lot-scrollbar')
      await checkScreen(page)
    })
  }
})

// BUG-288.
for (const leading of [true, false]) {
  test(`at 360 by 640 with the bid form open, ${leading ? 'leading' : 'not leading'}, Watch and Close sit on the photo`, async ({
    page,
    context,
    baseURL,
  }) => {
    if (leading) await bidAsPriya(baseURL!, 1308)
    await signIn(context, baseURL!, 'priya@example.com')
    await page.setViewportSize({ width: 360, height: 640 })
    await open(page, '/lots/1308')
    const lot = lotDialog(page)
    await expect(lot.getByRole('button', { name: 'Review bid' })).toBeVisible()
    if (leading) await expect(lot.getByRole('status').filter({ hasText: /winning/i })).toBeVisible()
    const photo = await box(photoOf(lot))
    const controls = [
      watch(lot),
      closeButton(page),
      lot.getByRole('button', { name: 'Zoom photo', exact: true }),
      lot.getByRole('button', { name: 'Previous photo', exact: true }),
      lot.getByRole('button', { name: 'Next photo', exact: true }),
    ]
    const place = lot.getByText('1 of 4', { exact: true })
    if (await place.isVisible()) controls.push(place)
    const boxes = []
    for (const control of controls) {
      await expect(control).toBeVisible()
      boxes.push({ name: (await control.getAttribute('aria-label')) ?? 'place', ...(await box(control)) })
    }
    for (const { name, ...found } of boxes.slice(0, 2)) {
      expect(on(found, photo), `${name} ${JSON.stringify(found)} on the photo ${JSON.stringify(photo)}`).toBe(true)
    }
    const overlaps = []
    for (const [at, a] of boxes.entries()) {
      for (const b of boxes.slice(at + 1)) if (!apart(a, b)) overlaps.push(`${a.name} overlaps ${b.name}`)
    }
    expect(overlaps).toEqual([])
    await shoot(page, leading ? 'lot-leading' : 'lot-not-leading')
    await checkScreen(page)
  })
}

// BUG-291: with no close button, the title keeps the mockup's room at its right: the dialog's 24
// pixels (16 at 670 and below) and the title's own 52.
test.describe('the four reason dialogs', () => {
  const INSULT = 'Comment containing a personal insult.'

  test.beforeEach(async ({ context, baseURL }) => {
    execFileSync('bin/sample-admin', { cwd: root })
    await signIn(context, baseURL!, 'admin@example.com')
  })

  /** The room at the right of a dialog's title, from the dialog's edge to the end of its text box. */
  async function rightRoom(page: Page, name: string) {
    const dialog = page.getByRole('dialog', { name })
    await expect(dialog).toBeVisible()
    return dialog.evaluate((element) => {
      const title = element.querySelector('h2')!
      const room = parseFloat(getComputedStyle(title).paddingRight)
      return element.getBoundingClientRect().right - title.getBoundingClientRect().right + room
    })
  }

  async function check(page: Page, name: string, ask: () => Promise<void>, shot: string) {
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await ask()
      expect(await rightRoom(page, name), `${name} at ${width}`).toBeCloseTo(width > 670 ? 76 : 68, 0)
      await shoot(page, shot)
      await page.keyboard.press('Escape')
      await expect(page.getByRole('dialog', { name })).toHaveCount(0)
    }
  }

  test('Remove a listing', async ({ page }) => {
    await open(page, '/admin/listings')
    await page.getByLabel('Title or lot number').fill('braun')
    await page.getByLabel('Title or lot number').press('Enter')
    await page.waitForLoadState('networkidle')
    const row = page.getByRole('main').getByRole('listitem').first()
    await check(page, 'Remove this listing?', () => row.getByRole('button', { name: 'Remove' }).click(), 'a-remove')
  })

  test('Suspend and Restore', async ({ page }) => {
    await open(page, '/admin/accounts')
    const field = page.getByLabel('Display name or email')
    await field.fill('Theo Lindqvist')
    await field.press('Enter')
    await page.waitForLoadState('networkidle')
    const row = page.getByRole('main').getByRole('listitem').filter({ hasText: 'Theo Lindqvist' })
    await check(page, 'Suspend this account?', () => row.getByRole('button', { name: 'Suspend' }).click(), 'a-suspend')
    sql(`UPDATE users SET suspended_at = now() WHERE email = 'theo@example.com'`)
    await page.reload()
    await field.fill('Theo Lindqvist')
    await field.press('Enter')
    await page.waitForLoadState('networkidle')
    await check(page, 'Restore this account?', () => row.getByRole('button', { name: 'Restore' }).click(), 'a-restore')
  })

  test('Remove a rating', async ({ page }) => {
    sql(
      `WITH sold AS (UPDATE auctions SET status = 'sold', current_price_cents = 78000, bid_count = 9
         FROM listings WHERE listings.id = listing_id AND lot_number = 1309
         RETURNING auctions.id, listings.seller_id),
       sale AS (INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
           seller_amount_cents, status, pay_by_at, paid_at)
         SELECT sold.id, (SELECT id FROM users WHERE email = 'priya@example.com'), seller_id, 78000, 3900,
           74100, 'paid', now() + interval '1 day', now()
         FROM sold RETURNING id, buyer_id, seller_id)
       INSERT INTO ratings (order_id, rater_id, rated_id, stars, comment, created_at)
         SELECT id, buyer_id, seller_id, 2, '${INSULT}', now() FROM sale`,
    )
    await page.goto('/lots/1268')
    await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
    await page.waitForURL(/\/profiles\/\d+$/)
    await page.waitForLoadState('networkidle')
    const rating = page.getByRole('main').getByRole('listitem').filter({ hasText: INSULT })
    await check(page, 'Remove this rating?', () => rating.getByRole('button', { name: 'Remove' }).click(), 'a-rating-remove')
  })
})

// BUG-295.
test('Receipt found for a closed Technics receipt shows "$790 maximum", as v-receipt draws it', async ({ page }) => {
  const code = sql(
    `SELECT receipt_code FROM bids JOIN auctions ON auctions.id = bids.auction_id
     JOIN listings ON listings.id = auctions.listing_id WHERE lot_number = 1254 AND sequence = 9`,
  )
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/verify')
    await page.getByRole('textbox', { name: 'Receipt code' }).fill(code)
    await page.getByRole('button', { name: 'Check receipt' }).click()
    const dialog = page.getByRole('dialog', { name: 'Receipt found' })
    const place = dialog.getByRole('list', { name: 'Its place in the bid log' })
    const marked = place.getByRole('listitem').filter({ hasText: 'This receipt' })
    await expect(marked).toContainText('$790 maximum')
    await expect(place.getByRole('listitem').filter({ hasText: 'Bid 8' })).toContainText('$770 maximum')
    await expect(place).not.toContainText('Matches')
    await shoot(page, 'v-receipt')
    await checkScreen(page)
  }
})

// BUG-296.
test('an expired confirmation link says "This link won’t work", with the curly apostrophe', async ({ page }) => {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await open(page, '/confirm-email?token=made-up')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('This link won’t work')
    await shoot(page, 'v-confirm-expired')
  }
})

// BUG-305: the banner, held and then let through, between a separate front end and the API.
test.describe('the banner arriving late', () => {
  let server: Server
  let frontEnd: FrontEnd
  let release = () => {}
  let held = Promise.resolve()

  test.beforeAll(async () => {
    server = createServer(async (asked, answer) => {
      const path = asked.url ?? ''
      if (path.startsWith('/api/featured')) await held
      const onward = send({ port: process.env.API_PORT, path, method: asked.method, headers: asked.headers }, (from) => {
        answer.writeHead(from.statusCode!, from.headers)
        from.pipe(answer)
      })
      onward.on('error', () => answer.destroy())
      asked.pipe(onward)
    })
    await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
    const api = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
    frontEnd = new FrontEnd(port(8), { API_INTERNAL_URL: api })
    await frontEnd.ready()
  })

  test.afterAll(async () => {
    await frontEnd?.stop()
    server?.closeAllConnections()
    server?.close()
  })

  const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })
  const heading = (page: Page) => page.getByRole('heading', { level: 1 })

  for (const width of [961, 965, 975, 980, 1200, 1280]) {
    test(`at ${width} the first sample title takes two lines, and the heading stays put`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 })
      held = new Promise<void>((resolve) => (release = resolve))
      let before: number
      try {
        await page.goto(frontEnd.url, { waitUntil: 'commit' })
        await expect(page.getByRole('main').getByRole('article').first()).toBeVisible()
        await expect(banner(page)).toHaveCount(0)
        before = (await box(heading(page))).y
      } finally {
        release()
      }
      const title = banner(page).getByRole('heading', { name: porsche })
      await expect(title).toBeVisible()
      const lines = await title.evaluate(
        (element) => element.getBoundingClientRect().height / parseFloat(getComputedStyle(element).lineHeight),
      )
      expect(Math.round(lines), 'title lines').toBe(2)
      // Above 980 the title is as b-browse draws it.
      if (width > 980) await expect(title).toHaveCSS('font-size', '58px')
      expect((await box(heading(page))).y).toBeCloseTo(before, 0)
      await shoot(page, 'b-browse-banner')
    })
  }
})

// BUG-307: the page's focus ring is a 3-pixel outline 3 pixels out, so it reaches 6 pixels.
for (const gap of [5.25, 5.75]) {
  test(`focus on a control ${gap} pixels below the open Filters panel closes it`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 })
    await open(page, '/')
    await page.getByRole('main').getByRole('button', { name: /^Filters/ }).click()
    const panel = page.getByRole('dialog', { name: 'Filters' })
    await expect(panel).toBeVisible()
    await panel.evaluate((element, gap) => {
      const { left, bottom } = element.getBoundingClientRect()
      const near = document.createElement('button')
      near.textContent = 'Near'
      Object.assign(near.style, { position: 'fixed', left: `${left}px`, top: `${bottom + gap}px`, margin: '0' })
      document.body.append(near)
    }, gap)
    await page.getByRole('button', { name: 'Near', exact: true }).focus()
    await expect(panel).toBeHidden()
  })
}
