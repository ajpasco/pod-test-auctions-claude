import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { formatTime } from '../lib/format.ts'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// Lot 1308 has 47 bids, a price of $128,500 and a leader whose hidden maximum is $129,000.
const zone = 'America/New_York'
test.use({ timezoneId: zone })

const receipt = (page: Page) => page.getByRole('dialog', { name: 'Bid accepted' })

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

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a bid with a minute left says it extended the auction and gives the new end', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  sql(
    "UPDATE auctions SET ends_at = date_trunc('milliseconds', clock_timestamp() + interval '1 minute') " +
      'FROM listings WHERE listings.id = auctions.listing_id AND listings.lot_number = 1308',
  )
  await page.goto('/lots/1308')
  await page.waitForLoadState('networkidle')

  const earliest = Date.now() + 120_000
  await page.getByRole('textbox', { name: /maximum/ }).fill('$131,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  const done = receipt(page)
  await expect(done).toBeVisible()
  const latest = Date.now() + 120_000

  await expect(done).toContainText('1989 Porsche 911 Turbo · Bid 48')
  const notice = done.getByText(/^Your bid came in the last two minutes, so the auction now ends at /)
  await expect(notice).toBeVisible()
  const said = await notice.textContent()
  const possible = [earliest, latest].map(
    (time) =>
      `Your bid came in the last two minutes, so the auction now ends at ${formatTime(new Date(time).toISOString(), zone)}.`,
  )
  expect(possible).toContain(said)
  await checkScreens(page)
})

test('a bid with hours left says nothing about an extension', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto('/lots/1308')
  await page.waitForLoadState('networkidle')
  await page.getByRole('textbox', { name: /maximum/ }).fill('$131,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(receipt(page)).toBeVisible()
  await expect(receipt(page)).not.toContainText('last two minutes')
})

test('the extended receipt is laid out like the mockup: ends in, then the notice, then the maximum', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  sql(
    "UPDATE auctions SET ends_at = date_trunc('milliseconds', clock_timestamp() + interval '1 minute') " +
      'FROM listings WHERE listings.id = auctions.listing_id AND listings.lot_number = 1308',
  )
  await page.goto('/lots/1308')
  await page.waitForLoadState('networkidle')
  await page.getByRole('textbox', { name: /maximum/ }).fill('$131,000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()

  const done = page.getByRole('dialog', { name: 'Bid accepted, auction extended', exact: true })
  await expect(done).toBeVisible()
  await expect(done.getByRole('heading', { name: 'Bid accepted', exact: true })).toBeVisible()

  const left = done.locator('time')
  await expect(left).toHaveText(/^(2m 00s|1m [0-5]\ds)$/)
  const red = await page.evaluate(() => {
    const probe = document.createElement('span')
    probe.style.color = 'var(--red)'
    document.body.append(probe)
    const color = getComputedStyle(probe).color
    probe.remove()
    return color
  })
  await expect(left).toHaveCSS('color', red)

  const notice = done.getByText(/^Your bid came in the last two minutes/)
  const maximumLabel = done.getByText('Your maximum', { exact: true })
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    const price = (await done.getByText('Current bid', { exact: true }).boundingBox())!
    const ends = (await done.getByText('Ends in', { exact: true }).boundingBox())!
    expect(Math.abs(price.y - ends.y), `${width}: current bid and ends in share the top row`).toBeLessThan(2)
    expect(ends.x, `${width}: ends in is beside the current bid`).toBeGreaterThan(price.x)
    const told = (await notice.boundingBox())!
    expect(told.y, `${width}: the notice is under the top row`).toBeGreaterThan(ends.y + ends.height)
    const maximum = (await maximumLabel.boundingBox())!
    expect(maximum.y, `${width}: the maximum is under the notice`).toBeGreaterThanOrEqual(told.y + told.height)
    const amount = (await done.getByText('$131,000', { exact: true }).boundingBox())!
    expect(Math.abs(amount.y - maximum.y), `${width}: the amount is on its label's row`).toBeLessThan(maximum.height)
    expect(amount.x, `${width}: the amount is on the right`).toBeGreaterThan(maximum.x + maximum.width)
  }
  await checkScreens(page)
})
