import { execFileSync } from 'node:child_process'
import { type BrowserContext, expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// Lot 1308 has 47 bids, a price of $128,500 and a leader whose hidden maximum is $129,000.
const range = 'Enter $129,000 to $1,000,000.'
const atLimit = 'Bidding has reached the $1,000,000 limit, so no higher bid is possible.'
const atHighest = 'Your maximum is already $1,000,000, the highest allowed.'

const lotDialog = (page: Page) => page.getByRole('dialog', { name: '1989 Porsche 911 Turbo' })
const review = (page: Page) => page.getByRole('dialog', { name: 'Review bid' })
const receipt = (page: Page) => page.getByRole('dialog', { name: 'Bid accepted' })
const maximumField = (page: Page) => page.getByRole('textbox', { name: /maximum/ })
const reviewButton = (page: Page) => page.getByRole('button', { name: 'Review bid' })

// The sample lots' times are written for a reader in New York.
test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

async function open(page: Page, address: string) {
  const response = await page.goto(address)
  await page.waitForLoadState('networkidle')
  return response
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

/** Counts the bids the browser sends. */
function countBids(page: Page) {
  const sent = { count: 0 }
  page.on('request', (request) => {
    if (request.method() === 'POST' && /\/api\/auctions\/\d+\/bids$/.test(request.url())) sent.count++
  })
  return sent
}

/** Enters a maximum on the open lot and confirms it. */
async function placeBid(page: Page, amount: string) {
  await maximumField(page).fill(amount)
  await reviewButton(page).click()
  await review(page).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(receipt(page)).toBeVisible()
}

async function asPerson(context: BrowserContext, baseURL: string, email: string) {
  await signIn(context, baseURL, email)
  return context.newPage()
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('$131,000 on lot 1308 is reviewed, confirmed and leads at $129,500 as bid 48', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const lot = lotDialog(page)
  // One increment above the price, and plus and minus move it by one increment.
  await expect(maximumField(page)).toHaveValue('$129,000')
  await expect(lot).toContainText('Enter $129,000 or more.')
  await expect(lot).toContainText('Only you can see your maximum until the close.')
  await expect(lot.getByRole('button', { name: 'Raise by $500' })).toBeVisible()
  await expect(lot.getByRole('button', { name: 'Lower by $500' })).toBeVisible()
  await checkScreens(page)

  await maximumField(page).fill('$131,000')
  await reviewButton(page).click()
  const check = review(page)
  for (const text of [
    '1989 Porsche 911 Turbo · Lot 1308',
    'Your maximum',
    '$131,000',
    'Current bid',
    '$128,500',
    'Time left',
    'The most you could pay is $131,000.',
    "Bids can't be withdrawn.",
    'Test mode: no real money moves.',
  ]) {
    await expect(check).toContainText(text)
  }
  await expect(check.locator('time')).toHaveText(/^03h (19m \d\d|20m 00)s$/)
  await checkScreens(page)

  await check.getByRole('button', { name: 'Confirm bid' }).click()
  const done = receipt(page)
  await expect(done).toContainText("You're winning")
  await expect(done).toContainText('1989 Porsche 911 Turbo · Bid 48')
  await expect(done.getByText('Current bid').locator('..')).toContainText('$129,500')
  await expect(done.getByText('Your maximum').locator('..')).toContainText('$131,000')
  await expect(done.getByText('Receipt code')).toBeVisible()
  await expect(done.getByTestId('receipt-code')).toHaveText(/^48-[0-9a-f]{12}$/)
  await expect(done.getByRole('button', { name: 'Raise bid' })).toHaveCount(0)
  await checkScreens(page)

  await done.getByRole('button', { name: 'View lot' }).click()
  await expect(done).toHaveCount(0)
  await expect(lot).toContainText("You're winning")
  await expect(lot).toContainText('Your maximum is $131,000.')
  await expect(lot).toContainText('48 bids')
  await expect(lot).toContainText('$129,500')
  await expect(lot.getByRole('textbox', { name: 'Raise your maximum' })).toHaveValue('$131,500')
  await expect(lot).toContainText('You can raise it, not lower it.')
  await checkScreens(page)

  // Their own maximum or less: the range starts where the field was filled in.
  await maximumField(page).fill('$131,000')
  await reviewButton(page).click()
  await expect(lot).toContainText('Enter $131,500 to $1,000,000.')
  await expect(review(page)).toHaveCount(0)

  // It stays after a reload, which asks the API again.
  await open(page, '/lots/1308')
  await expect(lot).toContainText('Your maximum is $131,000.')
  await expect(lot).toContainText('48 bids')
})

test('$129,000 on lot 1308 is accepted but outbid, with Raise bid', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await placeBid(page, '$129,000')
  const done = receipt(page)
  await expect(done).toContainText("You've been outbid")
  await expect(done).toContainText("Bid 48. Another bidder's maximum is higher.")
  await expect(done.getByText('Current bid').locator('..')).toContainText('$129,000')
  await expect(done.getByText('Your maximum').locator('..')).toContainText('$129,000')
  await expect(done.getByRole('button', { name: 'View lot' })).toHaveCount(0)
  await checkScreens(page)

  await done.getByRole('button', { name: 'Raise bid' }).click()
  await expect(done).toHaveCount(0)
  const lot = lotDialog(page)
  await expect(lot).toContainText("You've been outbid")
  await expect(lot).toContainText('48 bids')
  await expect(maximumField(page)).toHaveValue('$129,500')
  await expect(lot).toContainText('Enter $129,500 or more.')
  await checkScreens(page)
})

test('a wrong amount stays in the field with the range, and nothing is reviewed', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const sent = countBids(page)
  for (const amount of ['', 'abc', '$100,000', '$1,000,001', '$129,000.555']) {
    await maximumField(page).fill(amount)
    await reviewButton(page).click()
    await expect(lotDialog(page).getByText(range), amount).toBeVisible()
    await expect(maximumField(page), amount).toHaveValue(amount)
    await expect(maximumField(page), amount).toHaveAttribute('aria-invalid', 'true')
    await expect(review(page), amount).toHaveCount(0)
  }
  await checkScreens(page)
  expect(sent.count).toBe(0)

  // A right amount takes the message away.
  await maximumField(page).fill('$129,000.50')
  await reviewButton(page).click()
  await expect(review(page)).toContainText('$129,000.50')
  await expect(lotDialog(page).getByText(range)).toHaveCount(0)
})

test('$129,000.50 is accepted', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await placeBid(page, '$129,000.50')
  await expect(receipt(page)).toContainText("You're winning")
  await expect(receipt(page).getByText('Current bid').locator('..')).toContainText('$129,000.50')
  await expect(receipt(page).getByText('Your maximum').locator('..')).toContainText('$129,000.50')
})

test('at the $1,000,000 limit each person sees their own message and no review', async ({
  browser,
  baseURL,
}) => {
  // Two bids leave the Braun radio at $999,900, with Priya leading at $1,000,000.
  const people = {
    'maximiliana.f@example.com': atLimit,
    'priya@example.com': atHighest,
  }
  const pages: Page[] = []
  for (const [email, amount] of [
    ['maximiliana.f@example.com', '$999,400'],
    ['priya@example.com', '$1,000,000'],
  ]) {
    const page = await asPerson(await browser.newContext({ baseURL }), baseURL!, email)
    await open(page, '/lots/1309')
    await placeBid(page, amount)
    pages.push(page)
  }
  for (const [index, [email, message]] of Object.entries(people).entries()) {
    const page = pages[index]
    await open(page, '/lots/1309')
    const lot = page.getByRole('dialog', { name: 'Braun T3 pocket radio' })
    await expect(lot, email).toContainText('$999,900')
    await expect(lot.getByText(message), email).toBeVisible()
    const other = message === atLimit ? atHighest : atLimit
    await expect(lot.getByText(other), email).toHaveCount(0)
    await expect(reviewButton(page), email).toHaveCount(0)
    await expect(maximumField(page), email).toHaveCount(0)
    await checkScreens(page)
    await page.context().close()
  }
})

test('Edit bid keeps the amount and sends nothing', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const sent = countBids(page)
  await maximumField(page).fill('$131,000')
  await reviewButton(page).click()
  await review(page).getByRole('button', { name: 'Edit bid' }).click()
  await expect(review(page)).toHaveCount(0)
  await expect(maximumField(page)).toHaveValue('$131,000')
  await expect(lotDialog(page)).toContainText('47 bids')
  expect(sent.count).toBe(0)

  // Closing the review is the same.
  await reviewButton(page).click()
  await review(page).getByRole('button', { name: 'Close' }).click()
  await expect(review(page)).toHaveCount(0)
  await expect(lotDialog(page)).toBeVisible()
  await expect(maximumField(page)).toHaveValue('$131,000')
  await open(page, '/lots/1308')
  await expect(lotDialog(page)).toContainText('47 bids')
  expect(sent.count).toBe(0)
})

test('Confirm bid is disabled while pending, and a double click places one bid', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  // The answer waits, so the pending state can be seen.
  let release = () => {}
  const held = new Promise<void>((resolve) => (release = resolve))
  await page.route(/\/api\/auctions\/\d+\/bids$/, async (route) => {
    await held
    await route.continue()
  })
  await maximumField(page).fill('$131,000')
  await reviewButton(page).click()
  await review(page).getByRole('button', { name: 'Confirm bid' }).dblclick()
  const placing = review(page).getByRole('button', { name: 'Placing bid' })
  await expect(placing).toBeDisabled()
  await expect(review(page).getByRole('button', { name: 'Edit bid' })).toBeDisabled()
  await checkScreen(page)
  await placing.click({ force: true })
  release()
  await expect(receipt(page)).toHaveCount(1)
  await expect(receipt(page)).toContainText('Bid 48')
  await receipt(page).getByRole('button', { name: 'View lot' }).click()
  await expect(lotDialog(page)).toContainText('48 bids')
  await open(page, '/lots/1308')
  await expect(lotDialog(page)).toContainText('48 bids')
})

test('plus and minus move by one increment, which changes at $100', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  const lot = lotDialog(page)
  await maximumField(page).fill('$99')
  await lot.getByRole('button', { name: 'Raise by $1' }).click()
  await expect(maximumField(page)).toHaveValue('$100')
  await lot.getByRole('button', { name: 'Raise by $5' }).click()
  await expect(maximumField(page)).toHaveValue('$105')
  await lot.getByRole('button', { name: 'Lower by $5' }).click()
  await expect(maximumField(page)).toHaveValue('$100')
  await lot.getByRole('button', { name: 'Lower by $1' }).click()
  await expect(maximumField(page)).toHaveValue('$99')
})

test('the receipt code can be copied, and the button says so', async ({
  page,
  context,
  baseURL,
  browserName,
}) => {
  if (browserName === 'chromium') await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await placeBid(page, '$131,000')
  const code = await receipt(page).getByTestId('receipt-code').textContent()
  const copy = receipt(page).getByRole('button', { name: 'Copy receipt code' })
  await copy.click()
  await expect(receipt(page).getByRole('button', { name: 'Receipt code copied' })).toHaveText('Copied')
  if (browserName === 'chromium') {
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(code)
  }
  await checkScreen(page)
})

test("another signed-in person never sees this bidder's maximum", async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await placeBid(page, '$131,234.56')

  for (const email of ['theo@example.com', 'maximiliana.f@example.com', 'garage@example.com']) {
    const other = await asPerson(await browser.newContext({ baseURL }), baseURL!, email)
    const html = await (await open(other, '/lots/1308'))!.text()
    const api = await (await other.request.get('/api/lots/1308')).text()
    for (const [where, text] of [
      ['page', html],
      ['API', api],
      ['screen', await other.locator('body').innerText()],
    ]) {
      for (const shown of ['13123456', '131,234']) {
        expect(text, `${email} ${where}`).not.toContain(shown)
      }
    }
    await expect(lotDialog(other), email).toContainText('48 bids')
    await other.context().close()
  }
})

test('the Review bid button is in view on a 390 by 700 phone', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await page.setViewportSize({ width: 390, height: 700 })
  // The second has the longest title of the sample lots.
  for (const number of [1308, 1301]) {
    await open(page, `/lots/${number}`)
    await expect(reviewButton(page), String(number)).toBeInViewport({ ratio: 1 })
  }
})

test('a lot past its end offers no bid form', async ({ page, context, baseURL }) => {
  sql(
    "UPDATE auctions SET ends_at = now() - interval '1 minute' FROM listings " +
      'WHERE listings.id = auctions.listing_id AND lot_number = 1308',
  )
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await expect(lotDialog(page)).toContainText('This auction has ended.')
  await expect(maximumField(page)).toHaveCount(0)
  await expect(reviewButton(page)).toHaveCount(0)
})

test('Review bid stays in view on a 390 by 700 phone when outbid and when winning', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await page.setViewportSize({ width: 390, height: 700 })
  for (const [amount, standing] of [
    ['$129,000', "You've been outbid"],
    ['$140,000', "You're winning"],
  ]) {
    await open(page, '/lots/1308')
    await placeBid(page, amount)
    await open(page, '/lots/1308')
    await expect(lotDialog(page), standing).toContainText(standing)
    await expect(reviewButton(page), standing).toBeInViewport({ ratio: 1 })
  }
})

type Locator = ReturnType<Page['locator']>

/** Fails unless the first box ends where the second begins, or above it. */
async function expectAbove(upper: Locator, lower: Locator, what: string) {
  const top = await upper.boundingBox()
  const bottom = await lower.boundingBox()
  expect(top, what).not.toBeNull()
  expect(bottom, what).not.toBeNull()
  expect(top!.y + top!.height, what).toBeLessThanOrEqual(bottom!.y)
}

test('the standing sits above the price, and a leader sees their maximum on its own line', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const [amount, standing, own] of [
    ['$129,000', "You've been outbid", null],
    ['$131,000', "You're winning", 'Your maximum is $131,000.'],
  ] as const) {
    await open(page, '/lots/1308')
    await placeBid(page, amount)
    await open(page, '/lots/1308')
    const lot = lotDialog(page)
    const status = lot.getByRole('status').filter({ hasText: standing })
    await expect(status, standing).toHaveCount(1)
    await expect(status.locator('svg'), standing).toHaveCount(1)
    const price = lot.getByText('Current bid', { exact: true })
    await expectAbove(lot.getByText('Sold by Stuttgart Garage'), status, `${standing}: below the seller`)
    await expectAbove(status, price, `${standing}: above the price`)
    if (own) {
      const line = lot.getByText(own, { exact: true })
      await expect(line).toBeVisible()
      await expectAbove(price, line, 'the maximum is under the price')
      await expectAbove(line, maximumField(page), 'the maximum is above the field')
    } else {
      await expect(lot.getByText(/^Your maximum is/)).toHaveCount(0)
    }
    await checkScreens(page)
  }
})

test('the receipt puts its standing, with an icon, above the title', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const [amount, standing] of [
    ['$129,000', "You've been outbid"],
    ['$131,000', "You're winning"],
  ]) {
    await open(page, '/lots/1308')
    await placeBid(page, amount)
    const done = receipt(page)
    const tag = done.getByText(standing, { exact: true })
    await expect(tag.locator('svg'), standing).toHaveCount(1)
    await expectAbove(tag, done.getByRole('heading', { name: 'Bid accepted' }), standing)
  }
})

test('amounts with cents fit the review and the receipt on a 390 pixel phone', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await page.setViewportSize({ width: 390, height: 800 })
  const fits = async (dialog: Locator, amounts: string[]) => {
    const frame = (await dialog.boundingBox())!
    for (const amount of amounts) {
      const box = (await dialog.getByText(amount, { exact: true }).first().boundingBox())!
      expect(box.x, amount).toBeGreaterThanOrEqual(frame.x)
      expect(box.x + box.width, amount).toBeLessThanOrEqual(frame.x + frame.width)
    }
  }
  await open(page, '/lots/1308')
  await maximumField(page).fill('$129,000.50')
  await reviewButton(page).click()
  await fits(review(page), ['$129,000.50', '$128,500'])
  await review(page).getByRole('button', { name: 'Confirm bid' }).click()
  await fits(receipt(page), ['$129,000.50'])
  await checkScreen(page)
})
