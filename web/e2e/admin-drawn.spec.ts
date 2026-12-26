import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-75: the admin screens as the mockup draws them. On Accounts at 390 the tag and button start
// at the left edge under the name, emails are monospaced and avatars are black with white initials
// (BUG-270, BUG-262, #a-accounts). An admin's ratings on a profile have no "Ratings" heading, and
// the stars sit with Remove (BUG-265, #a-rating). The reason dialogs have no close (X) button
// (BUG-222, #a-remove, #a-suspend, #a-restore, #a-rating-remove).

const root = new URL('../../', import.meta.url).pathname
const shots = '../.pod/screenshots/STR-75'
// `before` while the code is as it was, `after` once this story is built.
const when = process.env.STR75_SHOTS ?? 'after'

const LONG = 'Maximiliana Featherstonehaugh'
const INSULT = 'Comment containing a personal insult.'

/** Runs a statement on the tests' own database, and returns the first value of a query. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'done = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
    'row = done.fetchone() if done.description else None\n' +
    "print(row[0] if row else '')"
  return execFileSync(
    'uv',
    ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement],
    { encoding: 'utf8' },
  ).trim()
}

const idOf = (email: string) => `(SELECT id FROM users WHERE email = '${email}')`
const adminActions = () => sql('SELECT count(*) FROM admin_actions')

/** Sells one of Theo's sample lots to this buyer, paid, and the buyer rates Theo. */
function soldAndRated(lot: number, buyer: string, stars: number, comment: string, on: string) {
  sql(
    `WITH sold AS (UPDATE auctions SET status = 'sold', current_price_cents = 78000, bid_count = 9
       FROM listings WHERE listings.id = listing_id AND lot_number = ${lot}
       RETURNING auctions.id, listings.seller_id),
     sale AS (INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
         seller_amount_cents, status, pay_by_at, paid_at)
       SELECT sold.id, ${idOf(buyer)}, seller_id, 78000, 3900, 74100, 'paid',
         timestamptz '${on}' + interval '1 day', timestamptz '${on}'
       FROM sold RETURNING id, buyer_id, seller_id)
     INSERT INTO ratings (order_id, rater_id, rated_id, stars, comment, created_at)
       SELECT id, buyer_id, seller_id, ${stars}, '${comment}', timestamptz '${on}'
       FROM sale`,
  )
}

const main = (page: Page) => page.getByRole('main')
const accountRow = (page: Page, name: string) =>
  main(page).getByRole('listitem').filter({ hasText: name })
const ratings = (page: Page) =>
  main(page).getByRole('list', { name: 'Ratings' }).getByRole('listitem')

async function box(locator: Locator) {
  const found = await locator.boundingBox()
  expect(found, 'the element is on the screen').not.toBeNull()
  return found!
}

/** A token's value as the browser computes it for a property, from styles/tokens.css. */
function token(page: Page, property: 'backgroundColor' | 'fontFamily', name: string) {
  return page.evaluate(
    ([property, name]) => {
      const probe = document.createElement('span')
      probe.style.setProperty(property === 'fontFamily' ? 'font-family' : 'background-color', `var(${name})`)
      document.body.append(probe)
      const value = getComputedStyle(probe)[property as 'fontFamily' | 'backgroundColor']
      probe.remove()
      return value
    },
    [property, name] as const,
  )
}

const style = (locator: Locator, property: 'backgroundColor' | 'color' | 'fontFamily') =>
  locator.evaluate((element, property) => getComputedStyle(element)[property], property)

/** Each width, in light and dark, with a screenshot of 1280 and 390 in light. */
async function checkScreens(page: Page, name: string) {
  for (const [width, label] of [
    [1280, 'desktop'],
    [768, ''],
    [390, 'phone'],
  ] as const) {
    await page.setViewportSize({ width, height: 900 })
    for (const colorScheme of ['dark', 'light'] as const) {
      await page.emulateMedia({ colorScheme })
      if (when === 'after') await checkScreen(page)
    }
    if (label) {
      await page.screenshot({ path: `${shots}/${when}-${name}-${label}.png`, fullPage: true })
    }
  }
  await page.setViewportSize({ width: 1280, height: 900 })
}

async function openAccounts(page: Page) {
  await page.goto('/admin/accounts')
  await page.waitForLoadState('networkidle')
}

async function openTheo(page: Page) {
  await page.goto('/lots/1268')
  await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')
}

test.use({ timezoneId: 'America/New_York' })

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
  // The sample accounts include the mockup's long name, Maximiliana Featherstonehaugh.
  await signIn(context, baseURL!, 'admin@example.com')
})

test('Accounts at 390: each tag and button start at the left edge, under the name, in line with the avatar', async ({
  page,
}) => {
  await openAccounts(page)
  await page.setViewportSize({ width: 390, height: 900 })
  for (const name of [LONG, 'Theo Lindqvist']) {
    const row = accountRow(page, name)
    const avatar = await box(row.getByText(name === LONG ? 'MF' : 'TL', { exact: true }))
    const heading = await box(row.getByRole('heading', { name }))
    const tag = await box(row.getByText('Active', { exact: true }))
    const button = await box(row.getByRole('button', { name: 'Suspend' }))
    expect(Math.round(avatar.x)).toBe(16)
    expect(Math.round(tag.x)).toBe(16)
    expect(tag.y).toBeGreaterThanOrEqual(heading.y + heading.height)
    expect(tag.y).toBeGreaterThanOrEqual(avatar.y + avatar.height)
    // The button follows the tag on the same line.
    expect(button.x).toBeGreaterThan(tag.x + tag.width)
    expect(Math.abs(button.y + button.height / 2 - (tag.y + tag.height / 2))).toBeLessThan(4)
  }
  await checkScreens(page, 'accounts')
})

test('Accounts at 1280: tag and button at the row’s right, and every email in the monospaced face', async ({
  page,
}) => {
  await openAccounts(page)
  const mono = await token(page, 'fontFamily', '--mono')
  const row = accountRow(page, 'Theo Lindqvist')
  const whole = await box(row)
  const avatar = await box(row.getByText('TL', { exact: true }))
  const heading = await box(row.getByRole('heading', { name: 'Theo Lindqvist' }))
  const tag = await box(row.getByText('Active', { exact: true }))
  const button = await box(row.getByRole('button', { name: 'Suspend' }))
  expect(Math.abs(button.x + button.width - (whole.x + whole.width))).toBeLessThan(2)
  expect(tag.x).toBeGreaterThan(heading.x + heading.width)
  // One line: the tag is level with the avatar.
  expect(Math.abs(tag.y + tag.height / 2 - (avatar.y + avatar.height / 2))).toBeLessThan(4)

  const emails = main(page).getByText(/@example\.com$/)
  expect(await emails.count()).toBeGreaterThan(2)
  for (const email of await emails.all()) expect(await style(email, 'fontFamily')).toBe(mono)
  expect(await style(row.getByRole('heading', { name: 'Theo Lindqvist' }), 'fontFamily')).not.toBe(mono)
})

test('avatars are the night token with white initials, in light and dark', async ({ page }) => {
  await openAccounts(page)
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    const night = await token(page, 'backgroundColor', '--night')
    const avatar = accountRow(page, 'Theo Lindqvist').getByText('TL', { exact: true })
    expect(await style(avatar, 'backgroundColor')).toBe(night)
    expect(await style(avatar, 'color')).toBe('rgb(255, 255, 255)')
  }
  await page.emulateMedia({ colorScheme: 'light' })
})

test('a long name at 390 is not cut off and nothing scrolls sideways', async ({ page }) => {
  await openAccounts(page)
  await page.setViewportSize({ width: 390, height: 900 })
  const row = accountRow(page, LONG)
  const heading = row.getByRole('heading', { name: LONG })
  await expect(heading).toBeVisible()
  const shown = await heading.evaluate((element) => ({
    cut: element.scrollWidth > element.clientWidth,
    right: element.getBoundingClientRect().right,
  }))
  expect(shown.cut).toBe(false)
  expect(shown.right).toBeLessThanOrEqual(390 - 16 + 1)
  await expect(row.getByText('maximiliana.f@example.com')).toBeVisible()
  await checkScreen(page)
})

test('an admin’s ratings have no heading, and the stars sit with Remove at 1280 and 390', async ({
  page,
}) => {
  sql(
    `INSERT INTO users (email, display_name, email_confirmed_at)
     VALUES ('owen@example.com', 'Owen Castellano', now())`,
  )
  soldAndRated(1309, 'owen@example.com', 2, INSULT, '2026-12-10T17:00Z')
  soldAndRated(1310, 'priya@example.com', 5, 'Keeps perfect time.', '2026-11-20T17:00Z')
  await openTheo(page)
  await expect(ratings(page)).toHaveCount(2)
  await expect(main(page).getByRole('heading', { name: 'Ratings' })).toHaveCount(0)

  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const item of await ratings(page).all()) {
      const whole = await box(item)
      const stars = await box(item.getByText(/· (Dec|Nov) 2026$/))
      const remove = await box(item.getByRole('button', { name: 'Remove' }))
      // Together: the stars just before Remove, on its line.
      expect(remove.x - (stars.x + stars.width)).toBeGreaterThanOrEqual(0)
      expect(remove.x - (stars.x + stars.width)).toBeLessThanOrEqual(16)
      expect(Math.abs(remove.y + remove.height / 2 - (stars.y + stars.height / 2))).toBeLessThan(4)
      if (width === 1280) {
        expect(Math.abs(remove.x + remove.width - (whole.x + whole.width))).toBeLessThan(2)
      } else {
        expect(Math.abs(stars.x - whole.x)).toBeLessThan(2)
      }
    }
  }
  await checkScreens(page, 'ratings')

  // Removing the last one leaves "No ratings yet." and still no heading.
  for (const comment of [INSULT, 'Keeps perfect time.']) {
    await ratings(page).filter({ hasText: comment }).getByRole('button', { name: 'Remove' }).click()
    const asking = page.getByRole('dialog', { name: 'Remove this rating?' })
    await asking.getByLabel('Reason').fill('Abusive.')
    await asking.getByRole('button', { name: 'Remove rating' }).click()
    await expect(asking).toBeHidden()
    await expect(ratings(page).filter({ hasText: comment })).toHaveCount(0)
  }
  await expect(main(page)).toContainText('No ratings yet.')
  await expect(main(page).getByRole('heading', { name: 'Ratings' })).toHaveCount(0)
  await checkScreens(page, 'ratings-none-left')
})

/** Each reason dialog: how to open it, and the button that keeps things as they are. */
const reasonDialogs = [
  {
    name: 'Remove this listing?',
    shot: 'dialog-remove-listing',
    keep: 'Keep listing',
    open: async (page: Page) => {
      await page.goto('/admin/listings')
      await page.waitForLoadState('networkidle')
      await page.getByLabel('Title or lot number').fill('braun')
      await page.getByLabel('Title or lot number').press('Enter')
      await page.waitForLoadState('networkidle')
      await main(page).getByRole('listitem').first().getByRole('button', { name: 'Remove' }).click()
    },
  },
  {
    name: 'Suspend this account?',
    shot: 'dialog-suspend',
    keep: 'Close',
    open: async (page: Page) => {
      await openAccounts(page)
      await accountRow(page, 'Theo Lindqvist').getByRole('button', { name: 'Suspend' }).click()
    },
  },
  {
    name: 'Restore this account?',
    shot: 'dialog-restore',
    keep: 'Close',
    open: async (page: Page) => {
      sql(`UPDATE users SET suspended_at = now() WHERE email = 'theo@example.com'`)
      await openAccounts(page)
      await accountRow(page, 'Theo Lindqvist').getByRole('button', { name: 'Restore' }).click()
    },
  },
  {
    name: 'Remove this rating?',
    shot: 'dialog-remove-rating',
    keep: 'Keep rating',
    open: async (page: Page) => {
      soldAndRated(1309, 'priya@example.com', 2, INSULT, '2026-12-10T17:00Z')
      await openTheo(page)
      await ratings(page).getByRole('button', { name: 'Remove' }).click()
    },
  },
]

for (const { name, shot, keep, open } of reasonDialogs) {
  test(`“${name}” has no close (X) button, at 1280 and 390`, async ({ page }) => {
    await open(page)
    const asking = page.getByRole('dialog', { name })
    await expect(asking).toBeVisible()
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 900 })
      // Only the drawn buttons: the one that does it and the one that keeps things.
      await expect(asking.getByRole('button')).toHaveCount(2)
      await expect(asking.getByRole('button', { name: keep, exact: true })).toHaveCount(1)
    }
    await checkScreens(page, shot)
    await asking.getByRole('button', { name: keep, exact: true }).click()
    await expect(asking).toBeHidden()
  })

  test(`Escape closes “${name}” and sends nothing`, async ({ page }) => {
    const before = adminActions()
    await open(page)
    const asking = page.getByRole('dialog', { name })
    await asking.getByLabel('Reason').fill('Typed, then thought better of it.')
    await page.keyboard.press('Escape')
    await expect(asking).toBeHidden()
    await page.waitForLoadState('networkidle')
    expect(adminActions()).toBe(before)
  })
}
