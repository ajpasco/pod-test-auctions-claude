import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { FrontEnd, port } from './support/front-end.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const signInToBid = 'Sign in to bid or watch. Lotline is invite-only.'
const ownListing = "You can't bid on your own listing."
const confirmFirst = 'Confirm your email to bid or sell.'
const notOpenYet = 'Bidding opens when the auction starts.'
const nextBid = 'Enter $2,900 or more.'

const dialog = (page: Page) => page.getByRole('dialog')
const cards = (page: Page) => page.getByRole('article', { includeHidden: true })
const card = (page: Page, title: string) => page.getByRole('article').filter({ hasText: title })
/** The part of the dialog that scrolls. */
const content = (page: Page) => dialog(page).locator(':scope > div').last()

// The sample lots' times are written for a reader in New York.
test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

async function open(page: Page, address: string) {
  const response = await page.goto(address)
  await page.waitForLoadState('networkidle')
  return response
}

const scrolled = (page: Page) => page.evaluate(() => scrollY)

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a card opens its lot over the catalog, which keeps its place', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 600 })
  const closings = {
    Back: () => page.goBack(),
    Escape: () => page.keyboard.press('Escape'),
    // The browser itself closes a dialog at the second one.
    'Escape twice': async () => {
      await page.keyboard.press('Escape')
      await page.keyboard.press('Escape')
    },
    Close: () => dialog(page).getByRole('button', { name: 'Close' }).click(),
  }
  await page.goto('/sign-in')
  await open(page, '/')
  for (const [name, close] of Object.entries(closings)) {
    const braun = card(page, 'Braun T3 pocket radio')
    await braun.scrollIntoViewIfNeeded()
    const place = await scrolled(page)
    expect(place, name).toBeGreaterThan(100)
    // Anywhere on the card will do.
    await braun.getByRole('img').click()
    await expect(page, name).toHaveURL('/lots/1309')
    await expect(dialog(page), name).toHaveAccessibleName('Braun T3 pocket radio')
    await expect(cards(page), name).toHaveCount(12)
    expect(await scrolled(page), name).toBe(place)

    await close()
    await expect(dialog(page), name).toHaveCount(0)
    await expect(page, name).toHaveURL('/')
    await expect(cards(page), name).toHaveCount(12)
    expect(await scrolled(page), name).toBe(place)
    await expect(braun.getByRole('link'), name).toBeFocused()
  }
})

test('the lot keeps the page of the catalog it was opened from', async ({ page }) => {
  sql(
    'WITH lots AS (INSERT INTO listings (seller_id, lot_number, title, description, category, ' +
      'location, starting_price_cents, length_days, status, published_at) ' +
      "SELECT seller_id, 3000 + n, 'Extra lot ' || n, description, category, location, " +
      "starting_price_cents, length_days, 'published', now() FROM listings, " +
      'generate_series(1, 13) n WHERE lot_number = 1268 RETURNING id, lot_number), ' +
      'photos AS (INSERT INTO listing_photos (listing_id, position, upload_key, small_key, ' +
      "medium_key, large_key, checked_at) SELECT lots.id, 1, 'uploads/extra-' || lots.id, " +
      'small_key, medium_key, large_key, now() FROM lots, listing_photos JOIN listings leica ' +
      'ON leica.id = listing_id WHERE leica.lot_number = 1268) ' +
      'INSERT INTO auctions (listing_id, status, starts_at, ends_at, current_price_cents) ' +
      "SELECT id, 'live', now(), now() + interval '6 days' + lot_number * interval '1 second', " +
      '10000 FROM lots',
  )
  await open(page, '/?page=2')
  await page.getByRole('link', { name: 'Extra lot 13' }).click()
  await expect(dialog(page)).toContainText('Lot 3013')
  await expect(dialog(page)).toContainText('Starting price')
  await expect(dialog(page)).toContainText('0 bids')
  await page.keyboard.press('Escape')
  await expect(page).toHaveURL('/?page=2')
  await expect(page.getByRole('article')).toHaveCount(1)
})

test("the lot's own address shows the same dialog, also after a reload", async ({ page }) => {
  await open(page, '/')
  await page.getByRole('link', { name: '1989 Porsche 911 Turbo' }).click()
  await expect(dialog(page)).toContainText('47 bids')
  // The history loads after the dialog opens, so its rows are part of the copy.
  await expect(dialog(page).getByRole('region', { name: 'Bid history' }).getByRole('listitem')).toHaveCount(4)
  // The time left differs from one moment to the next.
  const words = async () => (await dialog(page).innerText()).replaceAll(/\d+h \d+m \d+s/g, 'TIME')
  const opened = await words()

  await page.reload()
  for (const visit of ['reloaded', 'opened directly']) {
    await expect(page, visit).toHaveURL('/lots/1308')
    await expect(dialog(page), visit).toHaveCount(1)
    await expect(cards(page), visit).toHaveCount(12)
    await expect.poll(words, visit).toBe(opened)
    await page.goto('about:blank')
    expect((await open(page, '/lots/1308'))?.status()).toBe(200)
  }
  // Nothing in the app is behind it, so closing it leads to the catalog.
  await page.keyboard.press('Escape')
  await expect(page).toHaveURL('/')
  await expect(dialog(page)).toHaveCount(0)
  await expect(page.getByRole('article')).toHaveCount(12)
})

test('a lot opened from My listings is over the catalog and closes to My listings', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'theo@example.com')
  await open(page, '/my-listings')
  await page.getByRole('link', { name: 'Leica M6 Classic' }).click()
  await expect(dialog(page)).toContainText(ownListing)
  await expect(cards(page)).toHaveCount(12)
  await page.keyboard.press('Escape')
  await expect(page).toHaveURL('/my-listings')
  await expect(dialog(page)).toHaveCount(0)
  await expect(page.getByRole('heading', { name: 'My listings' })).toBeVisible()
})

test('the dialog shows everything about a live lot', async ({ page }) => {
  await open(page, '/lots/1308')
  const lot = dialog(page)
  for (const text of [
    'Live',
    'Lot 1308 · Cars',
    'Sold by Stuttgart Garage',
    'Current bid',
    '$128,500',
    '47 bids',
    'Ends in',
    'Bids rise by $500.',
    'G50 five-speed, matching numbers, Guards Red over black leather.',
    'Scottsdale, AZ',
  ]) {
    await expect(lot).toContainText(text)
  }
  await expect(lot.getByRole('heading', { name: '1989 Porsche 911 Turbo' })).toBeVisible()
  await expect(lot.locator('time').first()).toHaveText(/^03h (19m \d\d|20m 00)s$/)
  await expect(lot.locator('time').last()).toHaveText(/^[A-Z][a-z]{2} \d+, \d+:\d\d [AP]M E[SD]T$/)
  const photo = lot.getByRole('img', { name: '1989 Porsche 911 Turbo' })
  await expect
    .poll(() => photo.evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBeGreaterThan(0)
  expect((await lot.boundingBox())!.width).toBe(970)

  // The countdown ticks here too.
  await open(page, '/lots/1304')
  const left = lot.locator('time').first()
  await expect(left).toHaveText(/^1[12]m \d\ds$/)
  const before = await left.textContent()
  await expect(left).not.toHaveText(before!)
})

test('each person sees their own message where the bidding is', async ({ browser, baseURL }) => {
  sql("UPDATE users SET email_confirmed_at = NULL WHERE email = 'garage@example.com'")
  const messages = [signInToBid, ownListing, confirmFirst, nextBid]
  const people = [
    [null, signInToBid],
    ['theo@example.com', ownListing],
    ['garage@example.com', confirmFirst],
    ['priya@example.com', nextBid],
  ] as const
  for (const [email, message] of people) {
    const context = await browser.newContext({ baseURL })
    if (email) await signIn(context, baseURL!, email)
    const page = await context.newPage()
    await open(page, '/lots/1268')
    const lot = dialog(page)
    for (const each of messages) {
      await expect(lot.getByText(each), `${email}: ${each}`).toHaveCount(each === message ? 1 : 0)
    }
    await expect(lot.getByRole('textbox')).toHaveCount(message === nextBid ? 1 : 0)
    await checkScreens(page)

    const signInLink = lot.getByRole('link', { name: 'Sign in' })
    const sendAgain = lot.getByRole('button', { name: 'Send again' })
    await expect(signInLink).toHaveCount(message === signInToBid ? 1 : 0)
    await expect(sendAgain).toHaveCount(message === confirmFirst ? 1 : 0)
    if (message === confirmFirst) {
      await sendAgain.click()
      await expect(lot).toContainText('We sent a new link.')
    }
    if (message === signInToBid) {
      await signInLink.click()
      await expect(page).toHaveURL('/sign-in')
      await expect(dialog(page)).toHaveCount(0)
    }
    await context.close()
  }
})

test('a scheduled lot shows its start and starting price, and no countdown', async ({ page }) => {
  sql(
    "UPDATE auctions SET starts_at = '2099-12-21T00:05Z', ends_at = '2099-12-24T00:05Z' " +
      "WHERE status = 'scheduled'",
  )
  await open(page, '/lots/1312')
  const lot = dialog(page)
  for (const text of ['Scheduled', 'Lot 1312 · Other', 'Starting price', '$900', 'Starts', notOpenYet]) {
    await expect(lot).toContainText(text)
  }
  await expect(lot.locator('time')).toHaveText('Dec 207:05 PM EST')
  await expect(lot.getByText('Ends in')).toHaveCount(0)
  await expect(lot.getByText('Current bid')).toHaveCount(0)
  await checkScreens(page)
})

test('an unknown lot or a draft is not found, with a link to the auctions', async ({ page }) => {
  sql("INSERT INTO listings (seller_id, title, lot_number) SELECT id, 'A draft', 3001 FROM users LIMIT 1")
  for (const number of ['9999', '3001', 'x', '99999999999999999999']) {
    expect((await open(page, `/lots/${number}`))?.status(), number).toBe(404)
    await expect(page.getByRole('heading', { name: 'Lot not found', level: 1 })).toBeVisible()
    await expect(page.getByRole('banner')).toHaveCount(1)
    await expect(dialog(page)).toHaveCount(0)
    await expect(page.getByText('A draft')).toHaveCount(0)
  }
  await checkScreens(page)
  await page.getByRole('link', { name: 'See live auctions' }).click()
  await expect(page).toHaveURL('/')
  await expect(page.getByRole('article')).toHaveCount(12)
})

test('a lot that cannot be loaded says so over the catalog, and can be tried again', async ({
  page,
}) => {
  // This front end reaches the API until the test moves it away.
  const { createServer } = await import('node:http')
  let down = false
  const api = createServer(async (request, response) => {
    if (down && request.url === '/api/lots/1308') return response.destroy()
    const answer = await fetch(`${process.env.API_INTERNAL_URL}${request.url}`)
    response.writeHead(answer.status, { 'content-type': 'application/json' })
    response.end(await answer.text())
  })
  await new Promise<void>((resolve) => api.listen(port(4), '127.0.0.1', resolve))
  const frontEnd = new FrontEnd(port(3), { API_INTERNAL_URL: `http://127.0.0.1:${port(4)}` })
  try {
    await frontEnd.ready()
    await open(page, frontEnd.url)
    down = true
    await page.getByRole('link', { name: '1989 Porsche 911 Turbo' }).click()
    await expect(dialog(page)).toContainText("That didn't go through. Try again.")
    await expect(cards(page)).toHaveCount(12)
    await checkScreens(page)
    down = false
    await dialog(page).getByRole('button', { name: 'Try again' }).click()
    await expect(dialog(page)).toContainText('Lot 1308')
    await page.keyboard.press('Escape')
    await expect(dialog(page)).toHaveCount(0)
    await expect(page).toHaveURL(`${frontEnd.url}/`)
  } finally {
    await frontEnd.stop()
    api.closeAllConnections()
    api.close()
  }
})

test('a long description scrolls inside the dialog on a phone', async ({ page }) => {
  sql(`UPDATE listings SET description = '${'Original paint. '.repeat(125)}' WHERE lot_number = 1308`)
  await page.setViewportSize({ width: 390, height: 700 })
  await open(page, '/lots/1308')
  const box = (await dialog(page).boundingBox())!
  expect(box.height).toBeLessThanOrEqual(630)
  const place = dialog(page).getByText('Scottsdale, AZ')
  await expect(place).not.toBeInViewport()
  const { inside, shown } = await content(page).evaluate((element) => ({
    inside: element.scrollHeight,
    shown: element.clientHeight,
  }))
  expect(inside).toBeGreaterThan(shown)
  await place.scrollIntoViewIfNeeded()
  await expect(place).toBeInViewport()
  // The way out stays in reach.
  await expect(dialog(page).getByRole('button', { name: 'Close' })).toBeInViewport()
  await checkScreen(page)
})

test('on a phone the photo comes first, then the bidding, then the description', async ({
  page,
  context,
  baseURL,
}) => {
  await page.setViewportSize({ width: 390, height: 700 })
  const tops = (lot: ReturnType<typeof dialog>, message: string) =>
    Promise.all(
      [lot.getByRole('img'), lot.getByText(message), lot.getByText('Original paint.')].map(
        async (part) => (await part.boundingBox())!.y,
      ),
    )
  sql("UPDATE listings SET description = 'Original paint.'")
  sql("UPDATE users SET email_confirmed_at = NULL WHERE email = 'garage@example.com'")
  for (const [email, message, button] of [
    [null, signInToBid, 'Sign in'],
    ['garage@example.com', confirmFirst, 'Send again'],
  ] as const) {
    if (email) await signIn(context, baseURL!, email)
    // The second has the longest title of the sample lots.
    for (const number of [1268, 1301]) {
      await open(page, `/lots/${number}`)
      const lot = dialog(page)
      const [photo, bidding, description] = await tops(lot, message)
      expect(photo).toBeLessThan(bidding)
      expect(bidding).toBeLessThan(description)
      // The bid history comes before the button (REQ-24), which is reached by scrolling inside the dialog.
      const last = lot.getByRole(email ? 'button' : 'link', { name: button })
      const history = lot.getByRole('region', { name: 'Bid history' })
      await expect(history, `${number} ${button}`).toBeVisible()
      expect((await history.boundingBox())!.y).toBeLessThan((await last.boundingBox())!.y)
      await last.scrollIntoViewIfNeeded()
      await expect(last, `${number} ${button}`).toBeInViewport({ ratio: 1 })
      expect(await scrolled(page), `${number} ${button}`).toBe(0)
    }
  }
  // The close button is over the photo's corner, as far in as the heart will be (BUG-4).
  await content(page).evaluate((element) => element.scrollTo(0, 0))
  const photo = (await dialog(page).getByRole('img').boundingBox())!
  const close = (await dialog(page).getByRole('button', { name: 'Close' }).boundingBox())!
  expect(close.y - photo.y).toBeCloseTo(8, 0)
  expect(photo.x + photo.width - close.x - close.width).toBeCloseTo(8, 0)
})

/** The history rows that `close` covers: their boxes, as drawn, where they meet the button. */
async function rowsUnder(page: Page) {
  const close = (await dialog(page).first().getByRole('button', { name: 'Close' }).boundingBox())!
  const rows = dialog(page).first().getByRole('region', { name: 'Bid history' }).getByRole('listitem')
  const under: string[] = []
  for (const row of await rows.all()) {
    const box = (await row.boundingBox())!
    const meets =
      box.x < close.x + close.width &&
      close.x < box.x + box.width &&
      box.y < close.y + close.height &&
      close.y < box.y + box.height
    if (meets) under.push((await row.textContent()) ?? '')
  }
  return under
}

test('on a phone, Close stays clear of the bid history once the lot scrolls (BUG-360)', async ({
  page,
  context,
  baseURL,
}) => {
  await page.setViewportSize({ width: 390, height: 700 })
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const lot = dialog(page).first()
  const close = lot.getByRole('button', { name: 'Close' })
  const rows = lot.getByRole('region', { name: 'Bid history' }).getByRole('listitem')
  await expect(rows).toHaveCount(4)

  // Scrolled to Review bid, then a row at a time past the button.
  await lot.getByRole('button', { name: 'Review bid' }).scrollIntoViewIfNeeded()
  await expect(close).toBeInViewport()
  expect(await rowsUnder(page), 'scrolled to Review bid').toEqual([])
  for (const row of await rows.all()) {
    const top = (await row.boundingBox())!.y - (await close.boundingBox())!.y
    await content(page).evaluate((element, by) => element.scrollBy(0, by), top)
    expect(await rowsUnder(page), `${await row.textContent()} at the top`).toEqual([])
  }

  // On arrival from the receipt's View lot, which opens the lot already scrolled.
  await content(page).evaluate((element) => element.scrollTo(0, 0))
  await page.getByRole('textbox', { name: /maximum/ }).fill('$131,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  await page.getByRole('dialog', { name: 'Bid accepted' }).getByRole('button', { name: 'View lot' }).click()
  await expect(lot).toContainText("You're winning")
  await expect(rows.first()).toContainText('Bid 48')
  await expect(close).toBeInViewport()
  expect(await content(page).evaluate((element) => element.scrollTop), 'opened scrolled').toBeGreaterThan(0)
  expect(await rowsUnder(page), 'after View lot').toEqual([])
})

test('on a phone, the bid history keeps the mockup full width until it reaches Close (BUG-360)', async ({
  page,
  context,
  baseURL,
}) => {
  await page.setViewportSize({ width: 390, height: 700 })
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const lot = dialog(page).first()
  const history = lot.getByRole('region', { name: 'Bid history' })
  const rows = history.getByRole('listitem')
  await expect(rows).toHaveCount(4)

  // Unscrolled, as #b-lot draws it: each row ends at the history's right edge, under the price.
  expect(await content(page).evaluate((element) => element.scrollTop)).toBe(0)
  const edge = (await history.boundingBox())!
  for (const row of await rows.all()) {
    const box = (await row.boundingBox())!
    expect(box.x + box.width, `${await row.textContent()} unscrolled`).toBeCloseTo(edge.x + edge.width, 0)
  }
})

/**
 * Scrolls the lot a few pixels at a time from top to end, and at each step returns the history
 * rows that meet Close and the rows that are not level with it yet end short of the history's
 * right edge.
 */
async function sweepPastClose(page: Page) {
  return content(page).evaluate(async (element) => {
    const dialog = element.closest('dialog')!
    const close = dialog.querySelector('button[aria-label="Close"]')!
    const history = dialog.querySelector('section[aria-labelledby] ol')!.closest('section')!
    const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
    const [under, short] = [new Set<string>(), new Set<string>()]
    for (let top = 0; top <= element.scrollHeight - element.clientHeight + 4; top += 4) {
      element.scrollTo(0, top)
      await frame()
      const button = close.getBoundingClientRect()
      const edge = history.getBoundingClientRect().right
      for (const row of history.querySelectorAll('li')) {
        const box = row.getBoundingClientRect()
        const level = box.top < button.bottom && box.bottom > button.top
        const name = `${row.textContent} at ${element.scrollTop}`
        if (level && box.left < button.right && box.right > button.left) under.add(name)
        if (!level && Math.abs(box.right - edge) > 0.5) short.add(name)
      }
    }
    return { under: [...under], short: [...short] }
  })
}

// One test per window size, so each sweep has the whole time limit to itself (BUG-374).
for (const [width, height] of [
  [1280, 600],
  [1000, 600],
  [741, 600],
  [740, 600],
  [600, 700],
  [390, 700],
]) {
  test(`at ${width} by ${height}, rows level with Close keep clear of it and the rest stay full width (BUG-365)`, async ({
    page,
    context,
    baseURL,
  }) => {
    await signIn(context, baseURL!, 'priya@example.com')
    await page.setViewportSize({ width, height })
    await open(page, '/lots/1308')
    const rows = dialog(page).first().getByRole('region', { name: 'Bid history' }).getByRole('listitem')
    await expect(rows).toHaveCount(4)
    const { under, short } = await sweepPastClose(page)
    expect(under, `${width} by ${height}: rows under Close`).toEqual([])
    expect(short, `${width} by ${height}: rows narrowed away from Close`).toEqual([])
  })
}

/** A bid on `lot` through the API, as `email`'s own browser would send it. */
async function bidAs(baseURL: string, email: string, lot: number, dollars: number) {
  const { randomUUID } = await import('node:crypto')
  const { request } = await import('@playwright/test')
  const token = execFileSync('bin/sample-session', [email], {
    cwd: new URL('../../', import.meta.url).pathname,
    encoding: 'utf8',
  }).trim()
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

/**
 * Where the lot rests now, after two frames: the history rows that meet Close, and the rows that
 * are not level with it yet end short of the history's right edge.
 */
async function restingPastClose(page: Page) {
  return content(page).evaluate(async (element) => {
    const dialog = element.closest('dialog')!
    const close = dialog.querySelector('button[aria-label="Close"]')!
    const history = dialog.querySelector('section[aria-labelledby] ol')!.closest('section')!
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
    const button = close.getBoundingClientRect()
    const edge = history.getBoundingClientRect().right
    const [under, short] = [[] as string[], [] as string[]]
    for (const row of history.querySelectorAll('li')) {
      const box = row.getBoundingClientRect()
      const level = box.top < button.bottom && box.bottom > button.top
      if (level && box.left < button.right && box.right > button.left) under.push(row.textContent!)
      if (!level && Math.abs(box.right - edge) > 0.5) short.push(row.textContent!)
    }
    return { under, short }
  })
}

test('a live bid that arrives while the lot rests keeps its rows clear of Close (BUG-365)', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  const lot = dialog(page).first()
  const rows = lot.getByRole('region', { name: 'Bid history' }).getByRole('listitem')
  const positions = {
    // BUG-365's end position: the newest two rows are level with Close.
    '1280 by 600, scrolled to the end': async () => {
      await page.setViewportSize({ width: 1280, height: 600 })
      await content(page).evaluate((element) => element.scrollTo(0, element.scrollHeight))
    },
    // The first row level with Close, with the heading in view above it.
    '390 by 700, first row at Close': async () => {
      await page.setViewportSize({ width: 390, height: 700 })
      const top = (await rows.first().boundingBox())!.y - (await lot.getByRole('button', { name: 'Close' }).boundingBox())!.y
      await content(page).evaluate((element, by) => element.scrollBy(0, by), top)
    },
  }
  for (const [name, rest] of Object.entries(positions)) {
    truncate('users, rate_limits CASCADE')
    loadSampleData()
    await signIn(context, baseURL!, 'priya@example.com')
    await open(page, '/lots/1308')
    await expect(rows.first(), name).toContainText('Bid 47')
    await rest()
    const before = await restingPastClose(page)
    expect(before.under, `${name}: under Close before the bid`).toEqual([])
    expect(before.short, `${name}: narrowed before the bid`).toEqual([])

    await bidAs(baseURL!, 'theo@example.com', 1308, 140_000)
    await expect(rows.first(), name).toContainText('Bid 48')
    const after = await restingPastClose(page)
    expect(after.under, `${name}: under Close after the bid`).toEqual([])
    expect(after.short, `${name}: narrowed after the bid`).toEqual([])
  }
})

/**
 * Scrolls the lot from top to end, and returns the bid log rows that meet Close and the rows that
 * are not level with it yet end short of the log's right edge.
 */
async function sweepLogPastClose(page: Page) {
  return content(page).evaluate(async (element) => {
    const dialog = element.closest('dialog')!
    const close = dialog.querySelector('button[aria-label="Close"]')!
    const log = dialog.querySelector('ol[aria-label="Bid log"]')!
    const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
    const [under, short] = [new Set<string>(), new Set<string>()]
    for (let top = 0; top <= element.scrollHeight - element.clientHeight + 4; top += 4) {
      element.scrollTo(0, top)
      await frame()
      const button = close.getBoundingClientRect()
      const edge = log.getBoundingClientRect().right
      for (const row of log.querySelectorAll('li')) {
        const box = row.getBoundingClientRect()
        const level = box.top < button.bottom && box.bottom > button.top
        const name = `${row.textContent} at ${element.scrollTop}`
        if (level && box.left < button.right && box.right > button.left) under.add(name)
        if (!level && Math.abs(box.right - edge) > 0.5) short.add(name)
      }
    }
    return { under: [...under], short: [...short] }
  })
}

test("a cancelled or unsold lot's bid log keeps clear of Close too (BUG-365)", async ({
  page,
  context,
  baseURL,
}) => {
  test.setTimeout(180_000)
  // Theo's bicycle, live and then cancelled, so its log ends with the cancellation.
  await signIn(context, baseURL!, 'theo@example.com')
  sql(
    "UPDATE auctions SET status = 'live', starts_at = now() - interval '1 minute', " +
      "ends_at = now() + interval '5 days' FROM listings WHERE listings.id = listing_id AND lot_number = 1312",
  )
  await open(page, '/my-listings')
  await page.getByRole('main').getByRole('listitem').filter({ hasText: '1982 Masi Gran Criterium' })
    .getByRole('button', { name: 'Cancel' }).click()
  const confirm = page.getByRole('dialog', { name: 'Cancel this listing?' })
  await confirm.getByRole('button', { name: 'Cancel listing' }).click()
  await expect(confirm).toBeHidden()
  // A long description below the log lets its rows scroll up to Close.
  sql(`UPDATE listings SET description = '${'Original paint. '.repeat(200)}' WHERE lot_number IN (1312, 1249)`)
  for (const [number, entry] of [
    [1312, 'Cancelled'],
    [1249, 'Closed'],
  ] as const) {
    for (const [width, height] of [
      [1280, 600],
      [900, 600],
      [390, 700],
    ]) {
      await page.setViewportSize({ width, height })
      await open(page, `/lots/${number}`)
      await expect(dialog(page).getByRole('list', { name: 'Bid log' }).getByRole('listitem').first()).toContainText(entry)
      const { under, short } = await sweepLogPastClose(page)
      expect(under, `${number} at ${width} by ${height}: rows under Close`).toEqual([])
      expect(short, `${number} at ${width} by ${height}: rows narrowed away from Close`).toEqual([])
    }
  }
})

/**
 * Scrolls the open Bid log dialog a few pixels at a time from top to end, and returns the entries
 * whose shown part meets its Close, the entries whose shown part is not level with Close yet end
 * short of the log's right edge, and how far the dialog could scroll. Only the part of an entry
 * the content shows counts, so one half hidden under the title is judged by what is left of it.
 */
async function sweepBidLogDialog(page: Page) {
  return page
    .getByRole('dialog', { name: 'Bid log' })
    .locator(':scope > div')
    .last()
    .evaluate(async (element) => {
      const close = element.closest('dialog')!.querySelector(':scope > * > button[aria-label="Close"]')!
      const log = element.querySelector('ol[aria-label="Bid log"]')!
      const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
      const [under, short] = [new Set<string>(), new Set<string>()]
      const range = element.scrollHeight - element.clientHeight
      for (let top = 0; top <= range + 4; top += 4) {
        element.scrollTo(0, top)
        await frame()
        const button = close.getBoundingClientRect()
        const shown = element.getBoundingClientRect()
        const edge = log.getBoundingClientRect().right
        for (const row of log.querySelectorAll(':scope > li')) {
          const box = row.getBoundingClientRect()
          const [rowTop, rowBottom] = [Math.max(box.top, shown.top), Math.min(box.bottom, shown.bottom)]
          if (rowTop >= rowBottom) continue
          const level = rowTop < button.bottom && rowBottom > button.top
          const name = `${row.textContent} at ${element.scrollTop}`
          if (level && box.left < button.right && box.right > button.left) under.add(name)
          if (!level && Math.abs(box.right - edge) > 0.5) short.add(name)
        }
      }
      return { under: [...under], short: [...short], range }
    })
}

test("the Bid log dialog's entries stay full width as they scroll under its title (BUG-365)", async ({
  page,
  context,
  baseURL,
}) => {
  test.setTimeout(120_000)
  await signIn(context, baseURL!, 'priya@example.com')
  const log = page.getByRole('dialog', { name: 'Bid log' })
  for (const [width, height] of [
    [1280, 600],
    [390, 700],
  ]) {
    await page.setViewportSize({ width, height })
    await open(page, '/lots/1308')
    const history = dialog(page).first().getByRole('region', { name: 'Bid history' })
    await expect(history.getByRole('listitem')).toHaveCount(4)
    await history.getByRole('button', { name: 'View bid log' }).click()
    const entries = log.getByRole('list', { name: 'Bid log' }).getByRole('listitem')
    await expect(entries.first()).toContainText('Bid 47')
    const earlier = log.getByRole('button', { name: 'Show earlier bids' })
    while (await earlier.isVisible()) {
      const before = await entries.count()
      await earlier.click()
      await expect(entries).not.toHaveCount(before)
    }
    const { under, short, range } = await sweepBidLogDialog(page)
    expect(range, `${width} by ${height}: the log scrolls`).toBeGreaterThan(100)
    expect(under, `${width} by ${height}: entries under Close`).toEqual([])
    expect(short, `${width} by ${height}: entries narrowed away from Close`).toEqual([])
  }
})
