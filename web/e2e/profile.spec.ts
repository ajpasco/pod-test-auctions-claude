import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const main = (page: Page) => page.getByRole('main')
const comments = (page: Page) => page.getByRole('list', { name: 'Latest comments' }).getByRole('listitem')
const listings = (page: Page) => page.getByRole('list', { name: 'Listings' }).getByRole('listitem')

test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

const idOf = (email: string) => `(SELECT id FROM users WHERE email = '${email}')`

/** Sells one of Theo's sample lots, and the buyer pays on this day: what STR-32 and STR-43 bring. */
function sell(lot: number, buyer: string, paidOn: string, status = 'paid') {
  sql(
    `WITH sold AS (UPDATE auctions SET status = 'sold', current_price_cents = 78000, bid_count = 9
       FROM listings WHERE listings.id = listing_id AND lot_number = ${lot}
       RETURNING auctions.id, listings.seller_id)
     INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
         seller_amount_cents, status, pay_by_at, paid_at)
       SELECT sold.id, ${idOf(buyer)}, seller_id, 78000, 3900, 74100, '${status}',
         timestamptz '${paidOn}' + interval '1 day',
         CASE WHEN '${status}' = 'paid' THEN timestamptz '${paidOn}' END
       FROM sold`,
  )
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

test('a visitor opens the sample seller from "Sold by" on a lot', async ({ page }) => {
  sell(1309, 'maximiliana.f@example.com', '2026-11-20T17:00Z')
  sell(1310, 'priya@example.com', '2026-12-10T17:00Z')
  // The sample ratings are given on the sample sales.
  loadSampleData()

  await page.goto('/lots/1268')
  await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')

  await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Theo Lindqvist')
  await expect(main(page)).toContainText('4.5 · 2 ratings')
  // Only an admin sees the unpaid count (REQ-8 AC4, BUG-112).
  await expect(main(page)).not.toContainText('unpaid')
  await expect(comments(page)).toHaveCount(2)
  await expect(comments(page).first()).toContainText('Slow to reply, but the lens was perfect.')
  await expect(comments(page).first()).toContainText('4 · Dec 2026')
  await expect(comments(page).last()).toContainText('5 · Nov 2026')
  // A comment names no writer (REQ-9 AC2, BUG-110).
  await expect(comments(page).filter({ hasText: 'Priya Raman' })).toHaveCount(0)
  await expect(comments(page).filter({ hasText: 'Maximiliana Featherstonehaugh' })).toHaveCount(0)
  // A comment says nothing of its lot.
  await expect(comments(page).first()).not.toContainText('Lot')
  await expect(listings(page).filter({ hasText: 'Leica M6 Classic' })).toContainText(
    '$2,875 · 19 bids',
  )
  await expect(listings(page).filter({ hasText: 'Leica M6 Classic' })).toContainText('Live')
  // The two sold here, and the sample data's Technics sale. Its lamp's tag says "Unsold".
  await expect(listings(page).filter({ has: page.getByText('Sold', { exact: true }) })).toHaveCount(3)
  await expect(page.getByText('@example.com')).toHaveCount(0)
  await page.screenshot({ path: '../.pod/screenshots/STR-46/after-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/STR-46/after-phone.png', fullPage: true })
  await checkScreens(page)

  // A listing opens its lot.
  await listings(page).getByRole('link', { name: 'Leica M6 Classic' }).click()
  await expect(page.getByRole('dialog')).toContainText('Leica M6 Classic')
})

test('a new account opens its own profile from the profile menu', async ({
  page,
  context,
  baseURL,
}) => {
  // Priya's draft and her bid on a lot show nowhere on her profile.
  sql(`INSERT INTO listings (seller_id, title) VALUES (${idOf('priya@example.com')}, 'Half-written draft')`)
  sell(1302, 'priya@example.com', '2026-12-10T17:00Z', 'awaiting_payment')
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto('/')
  await page.waitForLoadState('networkidle')
  await page.getByRole('button', { name: 'Profile menu' }).click()
  await page.getByRole('navigation', { name: 'Menu' }).getByRole('link', { name: 'My profile' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')

  await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Priya Raman')
  await expect(main(page)).toContainText('No ratings yet.')
  // Not even to the account itself (REQ-8 AC4, BUG-112).
  await expect(main(page)).not.toContainText('unpaid')
  await expect(main(page)).not.toContainText('Half-written draft')
  await expect(main(page)).toContainText('No listings yet.')
  await page.screenshot({ path: '../.pod/screenshots/STR-46/after-empty-desktop.png', fullPage: true })
  await checkScreens(page)
})

/** Priya, with one order Unpaid and one awaiting payment: the ID of her profile. */
function priyaWithAnUnpaidOrder() {
  sell(1309, 'priya@example.com', '2026-11-20T17:00Z', 'unpaid')
  sell(1310, 'priya@example.com', '2026-12-10T17:00Z', 'awaiting_payment')
  execFileSync('bin/sample-admin', { cwd: new URL('../../', import.meta.url).pathname })
  return execFileSync(
    'uv',
    [
      'run',
      '--quiet',
      '--directory',
      '../api',
      'python',
      '-c',
      'import os, psycopg; print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
        `"SELECT id FROM users WHERE email = 'priya@example.com'").fetchone()[0])`,
    ],
    { encoding: 'utf8' },
  ).trim()
}

test('an admin sees how many orders the buyer left unpaid', async ({ page, context, baseURL }) => {
  const id = priyaWithAnUnpaidOrder()
  await signIn(context, baseURL!, 'admin@example.com')

  await page.goto(`/profiles/${id}`)
  const answer = await (await page.request.get(`/api/profiles/${id}`)).json()

  expect(answer.unpaid_order_count).toBe(1)
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await expect(main(page)).toContainText('1 unpaid order')
    await expect(main(page)).not.toContainText('1 unpaid orders')
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-admin-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-admin-phone.png', fullPage: true })
})

// A count that rises 48 hours after a close names that lot's winner (REQ-8 AC4, BUG-112).
for (const viewer of ['visitor', 'member', 'the account itself', 'suspended admin'] as const) {
  test(`a ${viewer} sees no unpaid count`, async ({ page, context, baseURL }) => {
    const id = priyaWithAnUnpaidOrder()
    const email = {
      visitor: null,
      member: 'theo@example.com',
      'the account itself': 'priya@example.com',
      'suspended admin': 'admin@example.com',
    }[viewer]
    if (viewer === 'suspended admin') {
      sql("UPDATE users SET suspended_at = now() WHERE email = 'admin@example.com'")
    }
    if (email) await signIn(context, baseURL!, email)

    await page.goto(`/profiles/${id}`)
    const answer = await (await page.request.get(`/api/profiles/${id}`)).text()

    expect(answer).toContain('Priya Raman')
    expect(answer).not.toContain('unpaid')
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Priya Raman')
      await expect(main(page)).not.toContainText('unpaid')
    }
    if (viewer === 'visitor') {
      await page.setViewportSize({ width: 1280, height: 800 })
      await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-visitor-desktop.png', fullPage: true })
      await page.setViewportSize({ width: 390, height: 800 })
      await page.screenshot({ path: '../.pod/screenshots/BUG-112/after-visitor-phone.png', fullPage: true })
    }
  })
}

test('an unknown or deleted account is not found', async ({ page }) => {
  sql(
    `UPDATE users SET email = NULL, display_name = NULL, password_hash = NULL, deleted_at = now()
       WHERE email = 'garage@example.com'`,
  )
  const deleted = execFileSync(
    'uv',
    [
      'run',
      '--quiet',
      '--directory',
      '../api',
      'python',
      '-c',
      'import os, psycopg; print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
        '"SELECT id FROM users WHERE deleted_at IS NOT NULL").fetchone()[0])',
    ],
    { encoding: 'utf8' },
  ).trim()
  for (const address of ['/profiles/999999', `/profiles/${deleted}`, '/profiles/x']) {
    const response = await page.goto(address)
    expect(response?.status(), address).toBe(404)
    await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Account not found')
    await expect(main(page).getByRole('link', { name: 'See live auctions' })).toBeVisible()
  }
  // A deleted seller's lot names no one to open.
  await page.goto('/lots/1308')
  await expect(page.getByRole('dialog')).toContainText('Sold by Deleted user')
  await expect(page.getByRole('dialog').getByRole('link', { name: 'Deleted user' })).toHaveCount(0)
})

test('a comment names no writer, even one whose account is deleted', async ({ page }) => {
  sell(1309, 'maximiliana.f@example.com', '2026-11-20T17:00Z')
  sell(1310, 'priya@example.com', '2026-12-10T17:00Z')
  loadSampleData()
  sql(
    `UPDATE users SET email = NULL, display_name = NULL, password_hash = NULL, deleted_at = now()
       WHERE email = 'maximiliana.f@example.com'`,
  )

  await page.goto('/lots/1268')
  await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')
  const id = page.url().split('/').pop()
  const answer = await (await page.request.get(`/api/profiles/${id}`)).text()

  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await expect(comments(page)).toHaveCount(2)
    for (const told of ['Priya Raman', 'Maximiliana Featherstonehaugh', 'Deleted user']) {
      await expect(comments(page).filter({ hasText: told })).toHaveCount(0)
    }
    // A comment is its text and its stars and month, with no writer line.
    await expect(comments(page).locator('b')).toHaveCount(0)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-110/after-desktop.png', fullPage: true })
  await page.setViewportSize({ width: 390, height: 800 })
  await page.screenshot({ path: '../.pod/screenshots/BUG-110/after-phone.png', fullPage: true })
  expect(answer).toContain('Slow to reply, but the lens was perfect.')
  for (const told of ['Priya Raman', 'Maximiliana', 'Deleted user', 'writer', 'rater']) {
    expect(answer).not.toContain(told)
  }
})
