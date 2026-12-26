import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-74: fields and selling forms as the mockup draws them. While a field shows an error, its hint
// goes and the error sits directly under the field (BUG-33, #a-invite-errors). The two hints that
// stay come after the error (BUG-228, #a-remove). The join page drops its invited line with errors
// (BUG-38, #v-join-errors). A live listing's locked start reads like the rest of the app and the
// edit form has only the drawn hints (BUG-121, BUG-125, #s-edit). The published dialog's status
// sits above its heading (BUG-71, #s-published).

const root = new URL('../../', import.meta.url).pathname
const shots = '../.pod/screenshots/STR-74'
// `before` while the code is as it was, `after` once this story is built.
const when = process.env.STR74_SHOTS ?? 'after'

const LOCKED =
  'The starting price, start time and length are fixed once a listing is live. ' +
  'To change them, cancel and list again.'
const REASON_HINT = 'Leave out names and emails.'
const RATING_HINT = 'Ratings are public and can’t be changed.'

// The seller is in New York, and the computer that runs the tests may not be.
test.use({ timezoneId: 'America/New_York' })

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

const main = (page: Page) => page.getByRole('main')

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

/** At each width, checks the layout while the screen is as drawn. */
async function atEachWidth(page: Page, check: () => Promise<void>) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await check()
  }
  await page.setViewportSize({ width: 1280, height: 900 })
}

async function box(locator: Locator) {
  const found = await locator.boundingBox()
  expect(found, 'the element is on the screen').not.toBeNull()
  return found!
}

/** The text starts directly under the control: at most 12 pixels below it. */
async function expectDirectlyUnder(control: Locator, text: Locator) {
  const above = await box(control)
  const below = await box(text)
  const gap = below.y - (above.y + above.height)
  expect(gap).toBeGreaterThanOrEqual(0)
  expect(gap).toBeLessThanOrEqual(12)
}

/** The first text ends before the second starts. */
async function expectAbove(first: Locator, second: Locator) {
  const top = await box(first)
  const bottom = await box(second)
  expect(top.y + top.height).toBeLessThanOrEqual(bottom.y)
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test('an invite refused shows its error directly under Email, with no hint', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await page.goto('/admin/invites')
  await page.waitForLoadState('networkidle')
  const email = main(page).getByLabel('Email')
  await email.fill('priya@example.com')
  await main(page).getByRole('button', { name: 'Send invite' }).click()
  const error = main(page).getByText('That person already has an account.')
  await expect(error).toBeVisible()
  await checkScreens(page, 'invite-errors')

  await expect(email).toHaveAccessibleDescription('That person already has an account.')
  await expect(main(page)).not.toContainText('The link works once, for 7 days.')
  await atEachWidth(page, () => expectDirectlyUnder(email, error))
})

/** Makes an invite whose email has gone out, and returns the address of its link. */
function invite(token: string) {
  const hash = createHash('sha256').update(token).digest('hex')
  sql(
    `WITH line AS (
       INSERT INTO admin_actions (admin_id, action)
       SELECT id, 'invite' FROM users WHERE email = 'admin@example.com' RETURNING id
     )
     INSERT INTO invites (email, token_hash, admin_action_id, expires_at)
     SELECT 'invited@example.com', '${hash}', id, now() + interval '7 days' FROM line`,
  )
  return `/join?token=${token}`
}

test('Create your account with wrong fields shows each error under its field, no hints and no invited line', async ({
  page,
}) => {
  const invited = "You've been invited to bid and sell on Lotline."
  const nameHint = '2 to 30 letters, numbers or spaces. Everyone can see it.'
  const passwordHint = 'At least 12 characters.'
  const field = (label: string) => main(page).getByLabel(label, { exact: true })
  await page.goto(invite('wrong-fields'))
  await page.waitForLoadState('networkidle')
  await expect(main(page).getByText(invited)).toBeVisible()

  await main(page).getByRole('button', { name: 'Create account' }).click()
  const errors = {
    'Display name': 'Use 2 to 30 letters, numbers or spaces.',
    Email: 'Enter an email like name@example.com.',
    Password: 'Use at least 12 characters.',
    'Password again': "The passwords don't match.",
  }
  await expect(main(page).getByText(errors.Email)).toBeVisible()
  await checkScreens(page, 'join-errors')

  await expect(main(page).getByText(invited)).toHaveCount(0)
  await expect(main(page)).not.toContainText(nameHint)
  await expect(main(page)).not.toContainText(passwordHint)
  for (const [label, error] of Object.entries(errors)) {
    await expect(field(label)).toHaveAccessibleDescription(error)
  }
  await atEachWidth(page, async () => {
    for (const [label, error] of Object.entries(errors)) {
      await expectDirectlyUnder(field(label), main(page).getByText(error, { exact: true }))
    }
  })

  // A wrong field put right gets its hint back, under it, while the others keep their errors.
  await field('Display name').fill('Marcus Oyelaran')
  await field('Email').fill('marcus@example.com')
  await main(page).getByRole('button', { name: 'Create account' }).click()
  await expect(field('Display name')).toHaveAccessibleDescription(nameHint)
  await expect(field('Display name')).not.toHaveAttribute('aria-invalid', 'true')
  await expect(field('Password')).toHaveAccessibleDescription(errors.Password)
  await expect(main(page)).not.toContainText(passwordHint)
  await expectDirectlyUnder(field('Display name'), main(page).getByText(nameHint))
})

test('removing a listing with no reason shows the error under Reason, then its hint', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await page.goto('/admin/listings')
  await page.waitForLoadState('networkidle')
  await page.getByLabel('Title or lot number').fill('braun')
  await page.getByLabel('Title or lot number').press('Enter')
  await page.waitForLoadState('networkidle')
  await main(page)
    .getByRole('listitem')
    .filter({ hasText: 'Braun T3 pocket radio' })
    .getByRole('button', { name: 'Remove' })
    .click()
  const dialog = page.getByRole('dialog', { name: 'Remove this listing?' })
  await dialog.getByRole('button', { name: 'Remove listing' }).click()
  const error = dialog.getByText('Give a reason of up to 500 characters.')
  await expect(error).toBeVisible()
  await checkScreens(page, 'remove-errors')

  const reason = dialog.getByLabel('Reason')
  const hint = dialog.getByText(REASON_HINT)
  await expect(hint).toBeVisible()
  await atEachWidth(page, async () => {
    await expectDirectlyUnder(reason, error)
    await expectAbove(error, hint)
  })
})

test('a 501-character rating comment shows the error, then the comment’s hint', async ({
  page,
  context,
  baseURL,
}) => {
  sql("UPDATE orders SET status = 'paid', paid_at = '2026-12-20T00:30Z'")
  const orderId = sql(
    'SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id' +
      ' JOIN listings ON listings.id = listing_id WHERE lot_number = 1254',
  )
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto(`/orders/${orderId}`)
  await page.waitForLoadState('networkidle')
  await main(page).getByRole('radio', { name: '5 stars' }).check()
  const comment = main(page).getByRole('textbox', { name: 'Comment (optional)' })
  await comment.fill('x'.repeat(501))
  await main(page).getByRole('button', { name: 'Post rating' }).click()
  const error = main(page).getByText('Keep the comment to 500 characters.')
  await expect(error).toBeVisible()
  await checkScreens(page, 'rating-errors')

  const hint = main(page).getByText(RATING_HINT)
  await expect(hint).toBeVisible()
  await expect(main(page)).not.toContainText('Up to 500 characters.')
  await atEachWidth(page, async () => {
    await expectDirectlyUnder(comment, error)
    await expectAbove(error, hint)
  })
})

test('a live listing’s edit form shows its start like the app and only the drawn hints', async ({
  page,
  context,
  baseURL,
}) => {
  sql(
    `UPDATE auctions SET status = 'live', starts_at = '2026-12-20 19:05 America/New_York',
       ends_at = now() + interval '5 days'
     FROM listings WHERE listings.id = listing_id AND lot_number = 1312`,
  )
  await signIn(context, baseURL!, 'theo@example.com')
  await page.goto('/my-listings')
  await page.waitForLoadState('networkidle')
  await main(page)
    .getByRole('listitem')
    .filter({ hasText: '1982 Masi Gran Criterium' })
    .getByRole('link', { name: 'Edit' })
    .click()
  await expect(page.getByRole('heading', { name: 'Edit listing', level: 1 })).toBeVisible()
  await page.waitForLoadState('networkidle')
  const start = main(page).getByLabel('Start time', { exact: true })
  await expect(start).toBeDisabled()
  await checkScreens(page, 'edit-live')

  await expect(start).toHaveValue('Dec 20, 7:05 PM EST')
  for (const gone of ['Up to 80 characters.', 'Up to 2,000 characters.', 'City and state.']) {
    await expect(main(page)).not.toContainText(gone)
  }
  for (const label of ['Title', 'Description', 'Location']) {
    await expect(main(page).getByLabel(label, { exact: true })).toHaveAccessibleDescription('')
  }
  await expect(main(page).getByText('1 to 8 photos.', { exact: false })).toBeVisible()
  await expect(main(page).getByText(LOCKED)).toHaveCount(1)
  await atEachWidth(page, () => expectAbove(start, main(page).getByText(LOCKED)))
})

/** Opens the preview of a whole draft, and publishes it. `start` is in SQL. */
async function publish(page: Page, start: string) {
  await page.goto('/sell')
  sql(
    "UPDATE listings SET title = 'Leica M6 Classic', description = '1986 body in black chrome.', " +
      "category = 'Cameras', location = 'Minneapolis, MN', starting_price_cents = 242500, " +
      `length_days = 3, starts_at = ${start} WHERE status = 'draft'`,
  )
  sql(
    'INSERT INTO listing_photos (listing_id, position, upload_key, checked_at, small_key, ' +
      "medium_key, large_key) SELECT draft.id, 1, 'uploads/test', now(), small_key, medium_key, " +
      'large_key FROM listings draft, listing_photos JOIN listings lot ON lot.id = listing_id ' +
      "WHERE draft.status = 'draft' AND lot.lot_number = 1268",
  )
  await page.reload()
  await page.waitForLoadState('networkidle')
  await main(page).getByRole('button', { name: 'Preview' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Publish' }).click()
  const dialog = page.getByRole('dialog', { name: 'Your listing is published' })
  await expect(dialog).toBeVisible()
  return dialog
}

for (const [moment, start, tag] of [
  ['for later', "date_trunc('minute', now()) + interval '2 days'", 'Scheduled'],
  ['now', 'NULL', 'Live'],
] as const) {
  test(`publishing ${moment} puts “${tag}” above “Your listing is published”`, async ({
    page,
    context,
    baseURL,
  }) => {
    await signIn(context, baseURL!, 'theo@example.com')
    const dialog = await publish(page, start)
    if (tag === 'Scheduled') await checkScreens(page, 'published')

    const status = dialog.getByText(tag, { exact: true })
    const heading = dialog.getByRole('heading', { name: 'Your listing is published' })
    await expect(status).toBeVisible()
    await atEachWidth(page, () => expectAbove(status, heading))
  })
}
