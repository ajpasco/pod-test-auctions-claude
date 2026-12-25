import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-50: an admin sees who wrote each rating on a profile and removes an abusive one with a
// reason (docs/mockup.html#a-rating, #a-rating-remove; REQ-9 AC2, AC3, REQ-11 AC1, D-24).

const root = new URL('../../', import.meta.url).pathname
const shots = '../.pod/screenshots/STR-50'
const NO_REASON = 'Give a reason of up to 500 characters.'
const INSULT = 'Comment containing a personal insult.'
const KIND = 'Keeps perfect time.'

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

const idOf = (email: string) => `(SELECT id FROM users WHERE email = '${email}')`

/** Sells one of Theo's sample lots to this buyer, paid, and the buyer rates Theo. */
function soldAndRated(lot: number, buyer: string, stars: number, comment: string | null, on: string) {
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
       SELECT id, buyer_id, seller_id, ${stars}, ${comment === null ? 'NULL' : `'${comment}'`},
         timestamptz '${on}'
       FROM sale`,
  )
}

/** The mockup's profile: Theo has a 2-star insult from Owen and Priya's 5 stars. */
function mockupRatings() {
  sql(
    `INSERT INTO users (email, display_name, email_confirmed_at)
     VALUES ('owen@example.com', 'Owen Castellano', now())`,
  )
  soldAndRated(1309, 'owen@example.com', 2, INSULT, '2026-12-10T17:00Z')
  soldAndRated(1310, 'priya@example.com', 5, KIND, '2026-11-20T17:00Z')
}

const main = (page: Page) => page.getByRole('main')
const ratings = (page: Page) => main(page).getByRole('list', { name: 'Ratings' }).getByRole('listitem')
const dialog = (page: Page) => page.getByRole('dialog', { name: 'Remove this rating?' })
const reason = (page: Page) => dialog(page).getByLabel('Reason')

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page, name?: string) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
      if (name && colorScheme === 'light' && width !== 768) {
        await page.screenshot({
          path: `${shots}/${name}-${width === 1280 ? 'desktop' : 'phone'}.png`,
          fullPage: true,
        })
      }
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

async function openTheo(page: Page) {
  await page.goto('/lots/1268')
  await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await page.waitForLoadState('networkidle')
}

async function askToRemove(page: Page, comment: string) {
  await ratings(page).filter({ hasText: comment }).getByRole('button', { name: 'Remove' }).click()
  await expect(dialog(page)).toBeVisible()
}

test.use({ timezoneId: 'America/New_York' })

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test('an admin sees each writer and removes the abusive rating', async ({ page, context, baseURL }) => {
  mockupRatings()
  await signIn(context, baseURL!, 'admin@example.com')
  await openTheo(page)

  await expect(main(page)).toContainText('3.5 · 2 ratings')
  await expect(ratings(page)).toHaveCount(2)
  await expect(ratings(page).first()).toContainText('Owen Castellano')
  await expect(ratings(page).first()).toContainText(INSULT)
  await expect(ratings(page).first()).toContainText('2 · Dec 2026')
  await expect(ratings(page).last()).toContainText('Priya Raman')
  await expect(ratings(page).last()).toContainText('5 · Nov 2026')
  await expect(ratings(page).getByRole('button', { name: 'Remove' })).toHaveCount(2)
  await checkScreens(page, 'after-profile')

  await askToRemove(page, INSULT)
  await expect(dialog(page)).toContainText('It will leave the profile and the average. The removal is logged.')
  await expect(dialog(page)).toContainText('The admin log can’t be changed. Leave out names and emails.')
  await reason(page).fill('Personal insult.')
  await checkScreens(page, 'after-dialog')
  await dialog(page).getByRole('button', { name: 'Remove rating' }).click()
  await expect(dialog(page)).toBeHidden()
  await expect(page.getByRole('status')).toHaveText('The rating is removed.')
  await expect(main(page)).toContainText('5.0 · 1 rating')
  await expect(ratings(page)).toHaveCount(1)
  await expect(main(page)).not.toContainText(INSULT)
  await checkScreens(page, 'after-removed')

  // The admin log has the removal and its reason.
  await page.goto('/admin/log')
  await page.waitForLoadState('networkidle')
  await expect(main(page)).toContainText('Personal insult.')

  // A visitor no longer sees it either.
  await context.clearCookies()
  await openTheo(page)
  await expect(main(page)).toContainText('5.0 · 1 rating')
  await expect(main(page)).not.toContainText(INSULT)
})

test('a reason is needed and at most 500 characters, and what was typed stays', async ({
  page,
  context,
  baseURL,
}) => {
  mockupRatings()
  await signIn(context, baseURL!, 'admin@example.com')
  await openTheo(page)
  await askToRemove(page, INSULT)

  await dialog(page).getByRole('button', { name: 'Remove rating' }).click()
  await expect(dialog(page).getByText(NO_REASON)).toBeVisible()
  await expect(reason(page)).toHaveAttribute('aria-invalid', 'true')
  await checkScreens(page, 'after-reason-missing')

  const long = 'x'.repeat(501)
  await reason(page).fill(long)
  await dialog(page).getByRole('button', { name: 'Remove rating' }).click()
  await expect(dialog(page).getByText(NO_REASON)).toBeVisible()
  await expect(reason(page)).toHaveValue(long)

  await dialog(page).getByRole('button', { name: 'Keep rating' }).click()
  await expect(dialog(page)).toBeHidden()
  await expect(main(page)).toContainText('3.5 · 2 ratings')
  await expect(ratings(page)).toHaveCount(2)
})

test('removing the only rating leaves "No ratings yet."', async ({ page, context, baseURL }) => {
  soldAndRated(1309, 'priya@example.com', 1, null, '2026-12-10T17:00Z')
  await signIn(context, baseURL!, 'admin@example.com')
  await openTheo(page)

  // A rating with no comment is listed for an admin all the same.
  await expect(ratings(page)).toHaveCount(1)
  await expect(ratings(page)).toContainText('Priya Raman')
  await ratings(page).getByRole('button', { name: 'Remove' }).click()
  await reason(page).fill('Abusive.')
  await dialog(page).getByRole('button', { name: 'Remove rating' }).click()
  await expect(dialog(page)).toBeHidden()

  await expect(main(page)).toContainText('No ratings yet.')
  await expect(ratings(page)).toHaveCount(0)
  await checkScreens(page, 'after-none-left')
})

test('a rating whose writer deleted their account names no one, to the admin too', async ({
  page,
  context,
  baseURL,
}) => {
  mockupRatings()
  sql(
    `UPDATE ratings SET rater_id = NULL WHERE rater_id = ${idOf('owen@example.com')};
     UPDATE users SET email = NULL, display_name = NULL, deleted_at = now()
       WHERE email = 'owen@example.com'`,
  )
  await signIn(context, baseURL!, 'admin@example.com')
  await openTheo(page)

  await expect(ratings(page)).toHaveCount(2)
  await expect(ratings(page).first()).toContainText(INSULT)
  await expect(main(page)).not.toContainText('Owen')
  await expect(main(page)).not.toContainText('Deleted user')
  await expect(ratings(page).first().getByRole('button', { name: 'Remove' })).toBeVisible()
})

for (const who of ['a visitor', 'the rated person', 'another account'] as const) {
  test(`${who} sees no writer and no Remove`, async ({ page, context, baseURL }) => {
    mockupRatings()
    if (who === 'the rated person') await signIn(context, baseURL!, 'theo@example.com')
    if (who === 'another account') await signIn(context, baseURL!, 'garage@example.com')
    const answers: string[] = []
    page.on('response', async (response) => {
      if (response.url().includes('/api/')) answers.push(await response.text().catch(() => ''))
    })
    await openTheo(page)

    await expect(main(page)).toContainText('3.5 · 2 ratings')
    await expect(main(page)).toContainText(INSULT)
    await expect(main(page).getByRole('button', { name: 'Remove' })).toHaveCount(0)
    const html = await page.content()
    for (const name of ['Owen Castellano', 'Priya Raman']) {
      expect(html).not.toContain(name)
      for (const answer of answers) expect(answer).not.toContain(name)
    }
  })
}
