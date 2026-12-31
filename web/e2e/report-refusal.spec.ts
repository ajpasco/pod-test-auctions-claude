import { execFileSync } from 'node:child_process'
import { type Browser, expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// REQ-18: a refused bid shows the support address and a Report a problem link (STR-62). Also the
// bugs it fixes: BUG-116 (Edit bid after a moved price), BUG-183 (a new amount after a lost
// answer) and BUG-120 (the short too-fast and failed reviews).

// Lot 1308 has 47 bids, a price of $128,500 and Theo leading with a hidden maximum of $129,000.
const support = process.env.SUPPORT_EMAIL ?? 'support@example.com'
const failed = "That didn't go through. Try again."
const bidsAddress = /\/api\/auctions\/\d+\/bids$/

const review = (page: Page) => page.getByRole('dialog', { name: 'Review bid' })
const receipt = (page: Page) => page.getByRole('dialog', { name: 'Bid accepted' })
const moved = (page: Page) => page.getByRole('dialog', { name: 'The price has moved' })
const notAccepted = (page: Page) => page.getByRole('dialog', { name: 'Bid not accepted' })
const lotDialog = (page: Page) => page.getByRole('dialog').first()
const maximumField = (page: Page) => page.getByRole('textbox', { name: /maximum/i })
const confirmButton = (page: Page) => review(page).getByRole('button', { name: 'Confirm bid' })
const reportLink = (scope: Page | Locator) => scope.getByRole('link', { name: 'Report a problem' })

test.use({ timezoneId: 'America/New_York' })

function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

const auctionOf = (lot: number) =>
  `(SELECT auctions.id FROM auctions JOIN listings ON listings.id = auctions.listing_id WHERE lot_number = ${lot})`
const userOf = (email: string) => `(SELECT id FROM users WHERE email = '${email}')`

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function reviewBid(page: Page, lot: number, amount: string) {
  await open(page, `/lots/${lot}`)
  await maximumField(page).fill(amount)
  await page.getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toBeVisible()
}

/** Another person, or the same one elsewhere, places a bid straight through the API. */
async function bidByApi(browser: Browser, baseURL: string, email: string, lot: number, cents: number) {
  const context = await browser.newContext({ baseURL })
  await signIn(context, baseURL, email)
  const session = await (await context.request.get('/api/session')).json()
  const lotNow = await (await context.request.get(`/api/lots/${lot}`)).json()
  const answer = await context.request.post(`/api/auctions/${lotNow.auction_id}/bids`, {
    headers: { 'X-CSRF-Token': session.csrf_token, Origin: new URL(baseURL).origin },
    data: { maximum_cents: cents, client_token: crypto.randomUUID() },
  })
  expect(answer.status(), await answer.text()).toBe(201)
  await context.close()
}

/** The report's address as text and its link, and what the link would send. */
async function expectReport(scope: Locator, message: string) {
  await expect(scope.locator('p', { hasText: 'Think this is wrong?' })).toContainText(support)
  const link = reportLink(scope)
  await expect(link).toBeVisible()
  const href = (await link.getAttribute('href'))!
  const url = new URL(href)
  expect(url.protocol).toBe('mailto:')
  expect(decodeURIComponent(url.pathname)).toBe(support)
  const subject = decodeURIComponent(url.searchParams.get('subject') ?? '')
  const body = decodeURIComponent(href.split('body=')[1] ?? '')
  expect(body).toContain(message)
  return { href, subject, body }
}

async function expectNoReport(page: Page) {
  await expect(reportLink(page)).toHaveCount(0)
  await expect(page.getByText(support)).toHaveCount(0)
}

async function shots(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await checkScreen(page)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

// Each refusal of REQ-18 AC1

test('ended: Bid not accepted shows the address and Report a problem', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  sql(`UPDATE auctions SET ends_at = now() - interval '1 second' WHERE id = ${auctionOf(1308)}`)
  await confirmButton(page).click()
  await expect(notAccepted(page)).toBeVisible()
  await expectReport(notAccepted(page), 'This auction has ended.')
  await shots(page)
})

test('price moved: the moved panel shows the address and Report a problem', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  await bidByApi(browser, baseURL!, 'maximiliana.f@example.com', 1308, 131_000_00)
  await bidByApi(browser, baseURL!, 'theo@example.com', 1308, 135_000_00)
  await confirmButton(page).click()
  await expect(moved(page)).toBeVisible()
  await expectReport(moved(page), 'Enter $132,000 to $1,000,000.')
  await shots(page)
})

test('too fast: the review shows the address and Report a problem', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (let index = 0; index < 20; index++) {
    await bidByApi(browser, baseURL!, 'priya@example.com', 1308, 130_000_00 + index * 1_000_00)
  }
  await reviewBid(page, 1308, '$200,000')
  await confirmButton(page).click()
  await expect(review(page).getByRole('alert')).toContainText("You're bidding too fast.")
  await expectReport(review(page), "You're bidding too fast. Wait a minute and try again.")
  await shots(page)
})

const changedDuringReview: [string, string, string][] = [
  ['cancelled', `UPDATE auctions SET status = 'cancelled' WHERE id = ${auctionOf(1308)}`, 'This auction was cancelled.'],
  ['not open yet', `UPDATE auctions SET status = 'scheduled' WHERE id = ${auctionOf(1308)}`, 'Bidding opens when the auction starts.'],
  [
    'own listing',
    `UPDATE auction_bidders SET user_id = ${userOf('priya@example.com')} WHERE bidder_number = 0 AND auction_id = ${auctionOf(1308)}`,
    "You can't bid on your own listing.",
  ],
  ['unconfirmed email', `UPDATE users SET email_confirmed_at = NULL WHERE email = 'priya@example.com'`, 'Confirm your email to bid or sell.'],
  ['suspended account', `UPDATE users SET suspended_at = now() WHERE email = 'priya@example.com'`, 'Your account is suspended.'],
]

for (const [name, statement, message] of changedDuringReview) {
  test(`${name}: the review shows the address and Report a problem`, async ({ page, context, baseURL }) => {
    await signIn(context, baseURL!, 'priya@example.com')
    await reviewBid(page, 1308, '$131,000')
    sql(statement)
    await confirmButton(page).click()
    await expect(review(page).getByRole('alert')).toContainText(message)
    await expectReport(review(page), message)
    await expect(receipt(page)).toHaveCount(0)
  })
}

test('the $1,000,000 limit, or a maximum already at it: the review shows the report', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  // Priya's own $1,000,000, placed elsewhere, is the highest allowed.
  await bidByApi(browser, baseURL!, 'priya@example.com', 1308, 1_000_000_00)
  await confirmButton(page).click()
  const highest = 'Your maximum is already $1,000,000, the highest allowed.'
  await expect(review(page).getByRole('alert')).toContainText(highest)
  await expectReport(review(page), 'Your maximum is already the highest allowed.')

  // A tie at $1,000,000 brings the price to the limit, so Theo can bid no higher.
  const other = await browser.newContext({ baseURL })
  await signIn(other, baseURL!, 'theo@example.com')
  const theo = await other.newPage()
  await reviewBid(theo, 1308, '$140,000')
  await bidByApi(browser, baseURL!, 'maximiliana.f@example.com', 1308, 1_000_000_00)
  await confirmButton(theo).click()
  const limit = 'Bidding has reached the $1,000,000 limit, so no higher bid is possible.'
  await expect(review(theo).getByRole('alert')).toContainText(limit)
  await expectReport(review(theo), limit)
  await other.close()
})

// The link

test('the link for lot 1308: its subject, and a body with the lot, title, time and message but no maximum', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  sql(`UPDATE auctions SET status = 'cancelled' WHERE id = ${auctionOf(1308)}`)
  await confirmButton(page).click()
  const { href, subject, body } = await expectReport(review(page), 'This auction was cancelled.')
  expect(subject).toBe('Refused bid on lot 1308')
  expect(href).toContain('subject=Refused%20bid%20on%20lot%201308')
  expect(body).toContain('Lot 1308')
  expect(body).toContain('1989 Porsche 911 Turbo')
  expect(body).toMatch(/[A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d{2} [AP]M E[SD]T/)
  expect(body).toContain('This auction was cancelled.')
  for (const maximum of ['131,000', '131000', '13100000']) expect(href).not.toContain(maximum)
  // A link the browser opens in the email app, not a page in the app.
  expect(await reportLink(review(page)).getAttribute('target')).toBeNull()
})

test('a title with "&", accents and a line break arrives whole, percent-encoded', async ({
  page,
  context,
  baseURL,
}) => {
  const title = 'Café & Crème Brûlée\nset'
  sql(`UPDATE listings SET title = E'Café & Crème Brûlée\\nset' WHERE lot_number = 1308`)
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await maximumField(page).fill('$131,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  sql(`UPDATE auctions SET status = 'cancelled' WHERE id = ${auctionOf(1308)}`)
  await confirmButton(page).click()
  const { href, subject, body } = await expectReport(review(page), 'This auction was cancelled.')
  expect(subject).toBe('Refused bid on lot 1308')
  expect(body).toContain(title.replace('\n', '\r\n'))
  expect(href).toContain('Caf%C3%A9%20%26%20Cr%C3%A8me%20Br%C3%BBl%C3%A9e%0D%0Aset')
  // Every line break is CRLF, and nothing is left unencoded.
  expect(href.replaceAll('%0D%0A', '')).not.toMatch(/%0A|%0D/)
  expect(href).not.toMatch(/[ \n\r]/)
  expect(href.split('?')[1].split('&').map((part) => part.split('=')[0])).toEqual(['subject', 'body'])
})

// No report

test('an ended session goes to sign-in, with no address and no report', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  sql(`DELETE FROM sessions WHERE user_id = ${userOf('priya@example.com')}`)
  await confirmButton(page).click()
  await expect(page).toHaveURL(/\/sign-in$/)
  await expectNoReport(page)
})

test('no answer within 10 seconds: the shared message with no report', async ({ page, context, baseURL }) => {
  test.setTimeout(60_000)
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  await page.route(bidsAddress, () => new Promise(() => {}))
  await confirmButton(page).click()
  await expect(review(page).getByRole('alert')).toHaveText(failed, { timeout: 15_000 })
  await expectNoReport(page)
})

test('the confirm-email, suspended, own-listing and limit panels offer no report', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  sql(`UPDATE users SET email_confirmed_at = NULL WHERE email = 'priya@example.com'`)
  await open(page, '/lots/1308')
  await expect(maximumField(page)).toHaveCount(0)
  await expectNoReport(page)

  sql(`UPDATE users SET email_confirmed_at = now(), suspended_at = now() WHERE email = 'priya@example.com'`)
  await open(page, '/lots/1308')
  await expect(maximumField(page)).toHaveCount(0)
  await expectNoReport(page)

  sql(`UPDATE users SET suspended_at = NULL WHERE email = 'priya@example.com'`)
  const seller = await browser.newContext({ baseURL })
  await signIn(seller, baseURL!, 'garage@example.com')
  const own = await seller.newPage()
  await open(own, '/lots/1308')
  await expect(own.getByText("You can't bid on your own listing.")).toBeVisible()
  await expectNoReport(own)
  await seller.close()

  await bidByApi(browser, baseURL!, 'theo@example.com', 1308, 1_000_000_00)
  await bidByApi(browser, baseURL!, 'maximiliana.f@example.com', 1308, 1_000_000_00)
  await open(page, '/lots/1308')
  await expect(
    lotDialog(page).getByText('Bidding has reached the $1,000,000 limit, so no higher bid is possible.'),
  ).toBeVisible()
  await expectNoReport(page)
})

// The bugs this story fixes

test('BUG-116: Edit bid after the price moved keeps the amount just reviewed', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  await bidByApi(browser, baseURL!, 'maximiliana.f@example.com', 1308, 131_000_00)
  await bidByApi(browser, baseURL!, 'theo@example.com', 1308, 135_000_00)
  await confirmButton(page).click()
  await moved(page).getByRole('textbox', { name: 'Your maximum' }).fill('$140,000')
  await moved(page).getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toContainText('$140,000')
  await review(page).getByRole('button', { name: 'Edit bid' }).click()
  await expect(maximumField(page)).toHaveValue('$140,000')
})

test('BUG-183: a new amount after a lost answer says the first bid stands and places the new one', async ({
  page,
  context,
  baseURL,
}) => {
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
  await review(page).getByRole('button', { name: 'Edit bid' }).click()
  await maximumField(page).fill('$140,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await confirmButton(page).click()
  // The first bid was taken. The new amount was not, and the bidder is told so and offered it.
  await expect(receipt(page)).toHaveCount(0)
  await expect(review(page)).toContainText(
    'Your earlier bid, $131,000, was already placed as bid 48, so $140,000 was not placed.',
  )
  await expectNoReport(page)
  await confirmButton(page).click()
  await expect(receipt(page)).toContainText('Bid 49')
  await expect(receipt(page)).toContainText('$140,000')
})

test('BUG-120: the too-fast and failed reviews are the short ones the mockup draws', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await reviewBid(page, 1308, '$131,000')
  await page.route(bidsAddress, (route) => route.abort('connectionreset'))
  await confirmButton(page).click()
  const failedReview = review(page)
  await expect(failedReview.getByRole('alert')).toHaveText(failed)
  await expect(failedReview).toContainText('1989 Porsche 911 Turbo · Lot 1308')
  await expect(failedReview).toContainText('Your maximum')
  await expect(failedReview).toContainText('Current bid')
  await expect(failedReview).not.toContainText('Time left')
  await expect(failedReview).not.toContainText('The most you could pay')
  await expect(failedReview).not.toContainText("Bids can't be withdrawn")
  await page.unroute(bidsAddress)
  await review(page).getByRole('button', { name: 'Edit bid' }).click()

  for (let index = 0; index < 20; index++) {
    await bidByApi(browser, baseURL!, 'priya@example.com', 1291, 5_000_00 + index * 100_00)
  }
  await reviewBid(page, 1308, '$131,000')
  await confirmButton(page).click()
  const fast = review(page)
  await expect(fast.getByRole('alert')).toContainText("You're bidding too fast.")
  await expect(fast).toContainText('Your maximum $131,000 · Lot 1308')
  await expect(fast).not.toContainText('Current bid')
  await expect(fast).not.toContainText('Time left')
  await expect(fast).not.toContainText('The most you could pay')
  await expect(fast).not.toContainText("Bids can't be withdrawn")
  await expect(fast.getByRole('button', { name: 'Confirm bid' })).toBeVisible()
  await expect(fast.getByRole('button', { name: 'Edit bid' })).toBeVisible()
})
