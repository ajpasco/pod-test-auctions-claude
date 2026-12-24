import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { type Browser, expect, type Page, request, test, type WebSocketRoute } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// Lot 1308 has 47 bids, a price of $128,500 and Theo leading with a hidden maximum of $129,000.
// Lot 1302 has 8 bids, a price of $620 and Stuttgart Garage leading with $650.
const failed = "That didn't go through. Try again."
const tooFast = "You're bidding too fast. Wait a minute and try again."
const suspended =
  "Your account is suspended. You can't bid, sell or rate, but you can pay for lots you've won."

const lotDialog = (page: Page) => page.getByRole('dialog', { name: '1989 Porsche 911 Turbo' })
const review = (page: Page) => page.getByRole('dialog', { name: 'Review bid' })
const receipt = (page: Page) => page.getByRole('dialog', { name: 'Bid accepted' })
const moved = (page: Page) => page.getByRole('dialog', { name: 'The price has moved' })
const notAccepted = (page: Page) => page.getByRole('dialog', { name: 'Bid not accepted' })
const maximumField = (page: Page) => page.getByRole('textbox', { name: /maximum/i })
const confirmButton = (page: Page) => review(page).getByRole('button', { name: 'Confirm bid' })
const bidsAddress = /\/api\/auctions\/\d+\/bids$/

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

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

/** Counts the bids the browser sends. */
function countBids(page: Page) {
  const sent = { count: 0 }
  page.on('request', (request) => {
    if (request.method() === 'POST' && bidsAddress.test(request.url())) sent.count++
  })
  return sent
}

/** Opens the lot as this person and gets as far as the review of this maximum. */
async function reviewBid(page: Page, lot: number, amount: string) {
  await open(page, `/lots/${lot}`)
  await maximumField(page).fill(amount)
  await page.getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toBeVisible()
}

/** Another person places a bid in their own browser. */
async function bidAs(browser: Browser, baseURL: string, email: string, lot: number, amount: string) {
  const context = await browser.newContext({ baseURL })
  await signIn(context, baseURL, email)
  const page = await context.newPage()
  await reviewBid(page, lot, amount)
  await confirmButton(page).click()
  await expect(receipt(page)).toBeVisible()
  await context.close()
}

/** The number of bids the lot shows after a reload, which asks the API again. */
async function bidCountAfterReload(page: Page) {
  await open(page, '/lots/1308')
  return lotDialog(page)
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a rival passes the maximum during review: the new minimum, the amount kept, no receipt', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  // Maximiliana leads at $129,500, then Theo's $135,000 makes the price $131,500.
  await bidAs(browser, baseURL!, 'maximiliana.f@example.com', 1308, '$131,000')
  await bidAs(browser, baseURL!, 'theo@example.com', 1308, '$135,000')

  await confirmButton(page).click()
  const dialog = moved(page)
  await expect(dialog).toBeVisible()
  await expect(dialog).toContainText('1989 Porsche 911 Turbo · Current bid $131,500')
  await expect(dialog.getByRole('textbox', { name: 'Your maximum' })).toHaveValue('$131,000')
  await expect(dialog.getByRole('textbox', { name: 'Your maximum' })).toHaveAttribute(
    'aria-invalid',
    'true',
  )
  await expect(dialog).toContainText('Enter $132,000 to $1,000,000.')
  await expect(receipt(page)).toHaveCount(0)
  await expect(review(page)).toHaveCount(0)
  await checkScreens(page)

  // The kept amount is still too low, so it stays here.
  await dialog.getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toHaveCount(0)
  await expect(dialog).toContainText('Enter $132,000 to $1,000,000.')

  // A new amount goes to the review, against the new price, and places the bid.
  await dialog.getByRole('textbox', { name: 'Your maximum' }).fill('$140,000')
  await dialog.getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toContainText('$131,500')
  await expect(review(page)).toContainText('$140,000')
  await confirmButton(page).click()
  await expect(receipt(page)).toContainText('Bid 50')
  await expect(receipt(page)).toContainText("You're winning")
})

test('the auction ends during review: "This auction has ended." and no receipt', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  sql(
    "UPDATE auctions SET ends_at = now() - interval '1 second' FROM listings " +
      'WHERE listings.id = auctions.listing_id AND lot_number = 1308',
  )
  await confirmButton(page).click()
  const dialog = notAccepted(page)
  await expect(dialog).toBeVisible()
  await expect(dialog.getByRole('alert')).toHaveText('This auction has ended.')
  await expect(dialog).toContainText('Your $131,000 maximum was not placed, so there is no receipt.')
  await expect(receipt(page)).toHaveCount(0)
  await expect(review(page)).toHaveCount(0)
  await checkScreens(page)

  await dialog.getByRole('button', { name: 'View result' }).click()
  await expect(dialog).toHaveCount(0)
  await expect(lotDialog(page)).toContainText('This auction has ended.')
  await expect(lotDialog(page)).toContainText('47 bids')
  await expect(maximumField(page)).toHaveCount(0)
})

test('the API takes the bid but its answer is lost: Confirm bid again gives one bid and its receipt', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  const sent = countBids(page)
  let lose = true
  await page.route(bidsAddress, async (route) => {
    if (!lose) return route.continue()
    // The bid reaches the API, which takes it, and the answer never reaches the page.
    await route.fetch()
    await route.abort('connectionreset')
  })
  await confirmButton(page).click()
  await expect(review(page).getByRole('alert')).toHaveText(failed)
  await expect(review(page)).toContainText('$131,000')
  await expect(receipt(page)).toHaveCount(0)
  await checkScreens(page)

  lose = false
  await confirmButton(page).click()
  await expect(receipt(page)).toContainText('Bid 48')
  await expect(receipt(page)).toContainText("You're winning")
  expect(sent.count).toBe(2)
  await expect(await bidCountAfterReload(page)).toContainText('48 bids')
})

test('Edit bid after a lost answer still places one bid', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  let lose = true
  await page.route(bidsAddress, async (route) => {
    if (!lose) return route.continue()
    await route.fetch()
    await route.abort('connectionreset')
  })
  await confirmButton(page).click()
  await expect(review(page).getByRole('alert')).toHaveText(failed)
  lose = false
  // Back to the form and to the review again: the same bid, not a second one.
  await review(page).getByRole('button', { name: 'Edit bid' }).click()
  await expect(maximumField(page)).toHaveValue('$131,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await confirmButton(page).click()
  await expect(receipt(page)).toContainText('Bid 48')
  await expect(await bidCountAfterReload(page)).toContainText('48 bids')
})

test('no answer for 10 seconds: the shared message, the amount kept and no receipt', async ({
  page,
  context,
  baseURL,
}) => {
  test.setTimeout(60_000)
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  // The request is held and never answered.
  await page.route(bidsAddress, () => new Promise(() => {}))
  const started = Date.now()
  await confirmButton(page).click()
  await expect(review(page).getByRole('alert')).toHaveText(failed, { timeout: 15_000 })
  expect(Date.now() - started).toBeGreaterThanOrEqual(9_500)
  await expect(review(page)).toContainText('$131,000')
  await expect(confirmButton(page)).toBeEnabled()
  await expect(receipt(page)).toHaveCount(0)
  await checkScreen(page)

  await review(page).getByRole('button', { name: 'Edit bid' }).click()
  await expect(maximumField(page)).toHaveValue('$131,000')
})

test('the 21st bid in a minute is refused, and works a minute later', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  // Twenty bids in the last minute, each raising Priya's own maximum.
  const session = await (await page.request.get('/api/session')).json()
  for (let index = 0; index < 20; index++) {
    const answer = await page.request.post('/api/auctions/' + (await auctionId(page)) + '/bids', {
      headers: { 'X-CSRF-Token': session.csrf_token, Origin: new URL(baseURL!).origin },
      data: { maximum_cents: 130_000_00 + index * 1_000_00, client_token: crypto.randomUUID() },
    })
    expect(answer.status(), String(index) + (await answer.text())).toBe(201)
  }
  await reviewBid(page, 1308, '$200,000')
  await confirmButton(page).click()
  await expect(review(page).getByRole('alert')).toHaveText(tooFast)
  await expect(review(page)).toContainText('$200,000')
  await expect(receipt(page)).toHaveCount(0)
  await checkScreens(page)

  // A minute later.
  sql("UPDATE bids SET accepted_at = accepted_at - interval '1 minute'")
  await confirmButton(page).click()
  await expect(receipt(page)).toContainText('Bid 68')
})

async function auctionId(page: Page): Promise<number> {
  const lot = await (await page.request.get('/api/lots/1308')).json()
  return lot.auction_id
}

test('a leader holding the price down is warned the price may rise, and it does', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  // Priya's $645 leaves Stuttgart Garage's $650 holding the price at $650. The warning names one
  // $10 increment at $650, never the exact $5 that would give away Priya's $645 (BUG-133).
  await bidAs(browser, baseURL!, 'priya@example.com', 1302, '$645')
  await signIn(context, baseURL!, 'garage@example.com')
  await reviewBid(page, 1302, '$700')
  const check = review(page)
  await expect(check).toContainText('New maximum')
  await expect(check).toContainText(
    'Your last maximum, $650, is holding the price down. Raising it may move the price up by as much as $10.',
  )
  await checkScreens(page)
  await confirmButton(page).click()
  await expect(receipt(page).getByText('Current bid').locator('..')).toContainText('$655')
})

test('a leader whose maximum is not holding the price sees no warning', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  // Theo's $129,000 leads lot 1308 at $128,500.
  await signIn(context, baseURL!, 'theo@example.com')
  await reviewBid(page, 1308, '$140,000')
  await expect(review(page)).not.toContainText('holding the price down')
  // Nor does a bidder who is not leading.
  const other = await browser.newContext({ baseURL })
  await signIn(other, baseURL!, 'priya@example.com')
  const priya = await other.newPage()
  await reviewBid(priya, 1302, '$700')
  await expect(review(priya)).not.toContainText('holding the price down')
  await other.close()
})

test('a suspended account opening a live lot sees why it cannot bid, with no form', async ({
  page,
  context,
  baseURL,
}) => {
  sql("UPDATE users SET suspended_at = now() WHERE email = 'priya@example.com'")
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const lot = lotDialog(page)
  await expect(lot.getByText(suspended)).toBeVisible()
  await expect(lot).toContainText('$128,500')
  await expect(maximumField(page)).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Review bid' })).toHaveCount(0)
  await checkScreens(page)
})

test('an admin opening a live lot sees that admins cannot bid, with no form', async ({
  page,
  context,
  baseURL,
}) => {
  // REQ-11 AC2 (BUG-185): the API refuses an admin's bid, so the form never shows.
  sql("UPDATE users SET is_admin = true WHERE email = 'priya@example.com'")
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const lot = lotDialog(page)
  await expect(lot.getByText("Admins can't bid.")).toBeVisible()
  await expect(lot).toContainText('$128,500')
  await expect(maximumField(page)).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Review bid' })).toHaveCount(0)
  await checkScreens(page)
})

// STR-61: the refusal screens follow the lot live. After Maximiliana's $131,000 and Theo's
// $135,000 the price is $131,500 with 49 bids. Maximiliana's $150,000 then makes it $135,500
// with 50 bids.
const root = new URL('../../', import.meta.url).pathname
// Tries come at growing waits, so a return can take a few seconds.
const back = { timeout: 15_000 }

/** A bid through the API, as `email`'s own browser would send it. */
async function apiBid(baseURL: string, email: string, lot: number, dollars: number) {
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

/** Puts the page's live connection through a switch: `cut` ends it and refuses new ones until `restore`. */
async function cuttable(page: Page) {
  let cut = false
  const open: WebSocketRoute[] = []
  await page.routeWebSocket(/\/ws$/, (socket) => {
    if (cut) {
      void socket.close()
      return
    }
    socket.connectToServer()
    open.push(socket)
  })
  return {
    async cut() {
      cut = true
      for (const socket of open.splice(0)) await socket.close()
    },
    restore() {
      cut = false
    },
  }
}

/** Priya's $131,000, passed by two rivals during her review, on the price-moved screen. */
async function priceMoves(page: Page, baseURL: string) {
  await reviewBid(page, 1308, '$131,000')
  await apiBid(baseURL, 'maximiliana.f@example.com', 1308, 131_000)
  await apiBid(baseURL, 'theo@example.com', 1308, 135_000)
  await confirmButton(page).click()
  const dialog = moved(page)
  await expect(dialog).toContainText('1989 Porsche 911 Turbo · Current bid $131,500')
  return dialog
}

test('another bid while the price-moved screen is open: its price, bids and time left follow the lot', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  const dialog = await priceMoves(page, baseURL!)
  await expect(dialog).toContainText('49 bids')
  await expect(dialog.locator('time').first()).toHaveText(/^03h \d\dm \d\ds$/)

  await apiBid(baseURL!, 'maximiliana.f@example.com', 1308, 150_000)
  await expect(dialog).toContainText('Current bid $135,500', { timeout: 1000 })
  await expect(dialog).toContainText('50 bids', { timeout: 1000 })
  await expect(dialog).not.toContainText('$131,500')
  // What she typed stays.
  await expect(dialog.getByRole('textbox', { name: 'Your maximum' })).toHaveValue('$131,000')
  await checkScreens(page)
})

test('the connection drops on a refusal screen: the price is marked last known, then catches up', async ({
  page,
  context,
  baseURL,
}) => {
  const live = await cuttable(page)
  await signIn(context, baseURL!, 'priya@example.com')
  const dialog = await priceMoves(page, baseURL!)

  await live.cut()
  await expect(dialog).toContainText('Last known bid $131,500')
  await expect(dialog).not.toContainText('Current bid')
  await expect(dialog.getByRole('status').filter({ hasText: /^Reconnecting$/ })).toBeVisible()
  await expect(dialog.getByText('Last known end')).toBeVisible()
  await checkScreens(page)

  await apiBid(baseURL!, 'maximiliana.f@example.com', 1308, 150_000)
  await page.waitForTimeout(500)
  await expect(dialog).toContainText('Last known bid $131,500')
  live.restore()

  await expect(dialog).toContainText('Current bid $135,500', back)
  await expect(dialog).toContainText('50 bids')
  await expect(dialog).not.toContainText('Last known')
})

test('Bid not accepted shows the lot\'s price and bids, and marks them last known while the connection is down', async ({
  page,
  context,
  baseURL,
}) => {
  const live = await cuttable(page)
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  sql(
    "UPDATE auctions SET ends_at = now() - interval '1 second' FROM listings " +
      'WHERE listings.id = auctions.listing_id AND lot_number = 1308',
  )
  await confirmButton(page).click()
  const dialog = notAccepted(page)
  await expect(dialog.getByText('Current bid', { exact: true }).locator('..')).toContainText('$128,500')
  await expect(dialog).toContainText('47 bids')

  await live.cut()
  await expect(dialog.getByText('Last known bid', { exact: true }).locator('..')).toContainText('$128,500')
  await expect(dialog.getByText('Current bid', { exact: true })).toHaveCount(0)
  await checkScreens(page)
})
