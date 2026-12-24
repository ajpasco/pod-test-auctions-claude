import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const root = new URL('../../', import.meta.url).pathname

const heading = (page: Page) => page.getByRole('heading', { name: 'Admin log', level: 1 })
const entries = (page: Page) => page.getByRole('main').getByRole('listitem')
const pages = (page: Page) => page.getByRole('navigation', { name: 'Pages' })

/** Runs a statement on the tests' own database. */
function runSql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** Adds an entry by the sample admin. `columns` and `values` are the ones its kind needs. */
const entry = (action: string, at: string, columns = '', values = '') =>
  `INSERT INTO admin_actions (admin_id, action, created_at${columns})
   SELECT id, '${action}', '${at}'${values} FROM users WHERE email = 'admin@example.com'`

/** Adds an invite and its entry. */
const invite = (at: string, columns: string, values: string) =>
  runSql(
    `WITH line AS (${entry('invite', at)} RETURNING id)
     INSERT INTO invites (admin_action_id, ${columns}) SELECT id, ${values} FROM line`,
  )

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
}

async function openLog(page: Page, query = '') {
  await page.goto(`/admin/log${query}`)
  await page.waitForLoadState('networkidle')
}

test.use({ timezoneId: 'America/Chicago' })

test.beforeEach(() => {
  truncate('users CASCADE')
  // The sample log needs the admin, so this leaves the log empty.
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test('an admin opens the log from the admin pages and reads both invites, newest first', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await page.goto('/admin/invites')
  await page.waitForLoadState('networkidle')
  for (const email of ['marcus.oyelaran@example.com', 'ines@example.com']) {
    await page.getByLabel('Email').fill(email)
    await page.getByRole('button', { name: 'Send invite' }).click()
    await expect(page.getByRole('status')).toHaveText(`Invite sent to ${email}.`)
  }
  const link = page.getByRole('navigation', { name: 'Admin' }).getByRole('link', { name: 'Admin log' })
  await link.click()
  await expect(page).toHaveURL('/admin/log')
  await expect(page).toHaveTitle('Admin log · Lotline')
  await expect(heading(page)).toBeVisible()
  await expect(link).toHaveAttribute('aria-current', 'page')
  await expect(page.getByText("Newest first. Entries can't be edited.")).toBeVisible()
  await expect(entries(page)).toHaveCount(2)
  await expect(entries(page).nth(0)).toContainText('Invited ines@example.com')
  await expect(entries(page).nth(1)).toContainText('Invited marcus.oyelaran@example.com')
  for (const each of await entries(page).all()) {
    await expect(each).toContainText('Invite not used yet.')
    await expect(each).toContainText(/Dana Whitfield · [A-Z][a-z]{2} \d+, \d+:\d\d [AP]M C[SD]T/)
  }
  // Nothing here changes an entry.
  await expect(page.getByRole('main').locator('button, input, textarea, select, form')).toHaveCount(0)
  await expect(pages(page)).toHaveCount(0)
  await checkScreens(page)
})

test('each kind of entry says what was done, to whom and why', async ({
  page,
  context,
  baseURL,
}) => {
  const theo = `(SELECT id FROM users WHERE email = 'theo@example.com')`
  invite('2026-12-01T17:00Z', 'expires_at', `'2026-12-08T17:00Z'`)
  invite(
    '2026-12-02T17:00Z',
    'expires_at, used_at, new_user_id',
    `'2026-12-09T17:00Z', '2026-12-03T17:00Z', ${theo}`,
  )
  invite('2026-12-03T17:00Z', 'expires_at, email', `now() + interval '1 day', 'marcus@example.com'`)
  runSql('INSERT INTO users (deleted_at) VALUES (now())')
  const gone = '(SELECT id FROM users WHERE deleted_at IS NOT NULL)'
  const why = ', reason'
  runSql(entry('suspend', '2026-12-04T17:00Z', `, user_id${why}`, `, ${gone}, 'Sold fakes twice.'`))
  runSql(entry('restore', '2026-12-05T17:00Z', `, user_id${why}`, `, ${theo}, 'Sent proof of purchase.'`))
  runSql(
    `INSERT INTO listings (seller_id, lot_number) VALUES (${theo}, 1277);
     INSERT INTO auctions (listing_id, status, starts_at, ends_at, current_price_cents)
       SELECT id, 'sold', now(), now(), 100 FROM listings WHERE lot_number = 1277;
     INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
         seller_amount_cents, pay_by_at)
       SELECT id, (SELECT id FROM users WHERE email = 'priya@example.com'), ${theo}, 100, 5, 95, now()
       FROM auctions WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1277);
     INSERT INTO ratings (order_id, rater_id, rated_id, stars)
       SELECT id, buyer_id, seller_id, 1 FROM orders
       WHERE auction_id = (SELECT id FROM auctions WHERE listing_id =
         (SELECT id FROM listings WHERE lot_number = 1277))`,
  )
  const lot = '(SELECT id FROM listings WHERE lot_number = 1277)'
  const rating = '(SELECT id FROM ratings)'
  runSql(
    entry('remove_listing', '2026-12-06T17:00Z', `, listing_id${why}`, `, ${lot}, 'The maker could not be confirmed.'`),
  )
  runSql(
    entry('remove_rating', '2026-12-07T17:00Z', `, rating_id${why}`, `, ${rating}, '${'insult'.repeat(83)}'`),
  )

  await signIn(context, baseURL!, 'admin@example.com')
  await openLog(page)
  const expected = [
    ['Removed a rating by Priya Raman', 'insult'.repeat(83), 'Dec 7'],
    ['Removed lot 1277', 'The maker could not be confirmed.', 'Dec 6'],
    ['Restored Theo Lindqvist', 'Sent proof of purchase.', 'Dec 5'],
    ['Suspended Deleted user', 'Sold fakes twice.', 'Dec 4'],
    ['Invited marcus@example.com', 'Invite not used yet.', 'Dec 3'],
    ['Invited Theo Lindqvist', 'Invite used.', 'Dec 2'],
    ['Invited someone', 'Invite expired. The address has been erased.', 'Dec 1'],
  ]
  await expect(entries(page)).toHaveCount(expected.length)
  for (const [index, [what, why, day]] of expected.entries()) {
    await expect(entries(page).nth(index).getByRole('paragraph')).toHaveText([
      what,
      why,
      // The time is the reader's own.
      `Dana Whitfield · ${day}, 11:00 AM CST`,
    ])
  }
  await checkScreens(page)
})

test('an empty log says so', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await openLog(page)
  await expect(heading(page)).toBeVisible()
  await expect(page.getByText('No admin actions yet.')).toBeVisible()
  await expect(entries(page)).toHaveCount(0)
  await expect(pages(page)).toHaveCount(0)
  await checkScreens(page)
})

test('a long log has pages with next and previous', async ({ page, context, baseURL }) => {
  runSql(
    `INSERT INTO admin_actions (admin_id, action, user_id, reason, created_at)
     SELECT id, 'restore', id, 'Reason ' || number || '.', now() - number * interval '1 hour'
     FROM users, generate_series(1, 49) AS number WHERE email = 'admin@example.com'`,
  )
  await signIn(context, baseURL!, 'admin@example.com')
  await openLog(page)
  const previous = pages(page).getByText('Previous')
  const next = pages(page).getByText('Next')

  async function expectPage(number: number, count: number, first: string) {
    await expect(pages(page)).toContainText(`Page ${number} of 3`)
    await expect(entries(page)).toHaveCount(count)
    await expect(entries(page).first()).toContainText(first)
  }

  await expectPage(1, 24, 'Reason 1.')
  await expect(previous).toBeDisabled()
  await checkScreens(page)
  await next.click()
  await expect(page).toHaveURL('/admin/log?page=2')
  await expectPage(2, 24, 'Reason 25.')
  await next.click()
  await expectPage(3, 1, 'Reason 49.')
  await expect(next).toBeDisabled()
  await previous.click()
  await expectPage(2, 24, 'Reason 25.')

  // An address typed by hand still shows a page.
  await openLog(page, '?page=99')
  await expectPage(3, 1, 'Reason 49.')
  await openLog(page, '?page=x')
  await expectPage(1, 24, 'Reason 1.')
})

test('a visitor and an ordinary user are refused', async ({ page, context, baseURL }) => {
  invite('2026-12-03T17:00Z', 'expires_at, email', `now() + interval '1 day', 'marcus@example.com'`)
  for (const person of [undefined, 'priya@example.com']) {
    if (person) await signIn(context, baseURL!, person)
    const answer = await page.goto('/admin/log')
    expect(answer?.status()).toBe(404)
    expect(await answer?.text()).not.toContain('marcus@example.com')
    await expect(heading(page)).toHaveCount(0)
    await expect(page.getByRole('link', { name: 'Admin log' })).toHaveCount(0)
  }
})
