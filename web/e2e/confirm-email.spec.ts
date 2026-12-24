import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { startParts } from './support/parts-app.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const root = new URL('../../', import.meta.url).pathname
const failed = "That didn't go through. Try again."
const confirmed = 'Your email is confirmed. You can bid and sell.'
const expired =
  'This confirmation link has been used or has expired. Links work once, for 24 hours.'
const asked = 'If this link was for an account, a new one is on its way. Open it within 24 hours.'
const sentAgain = 'We sent a new link.'

const main = (page: Page) => page.getByRole('main')
const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const sendAgain = (page: Page) => main(page).getByRole('button', { name: 'Send again' })
const status = (page: Page) => main(page).getByRole('status')
const alert = (page: Page) => main(page).getByRole('alert')

/** Runs a statement on the tests' own database, and returns the first value of a query. */
function runSql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'done = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
    'print(done.fetchone()[0] if done.description else "")'
  return execFileSync(
    'uv',
    ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement],
    { encoding: 'utf8' },
  ).trim()
}

const hash = (token: string) => createHash('sha256').update(token).digest('hex')

/** How many confirmation emails have been asked for. */
const emails = () =>
  Number(runSql("SELECT count(*) FROM notifications WHERE kind = 'confirm_email'"))

/** Makes a confirmation link for Priya whose email has gone out, and returns its address. */
function addLink(token: string, lasts = '24 hours') {
  runSql(
    `INSERT INTO account_tokens (kind, token_hash, user_id, expires_at)
     SELECT 'confirm_email', '${hash(token)}', id, now() + interval '${lasts}'
     FROM users WHERE email = 'priya@example.com'`,
  )
  return `/confirm-email?token=${token}`
}

/** Gives the newest link a known token, as the worker does when it sends the email. */
function sendNewest(token: string) {
  runSql(
    `UPDATE account_tokens SET token_hash = '${hash(token)}'
     WHERE id = (SELECT max(id) FROM account_tokens) AND token_hash IS NULL`,
  )
  return `/confirm-email?token=${token}`
}

const isConfirmed = () =>
  runSql("SELECT email_confirmed_at IS NOT NULL FROM users WHERE email = 'priya@example.com'") ===
  'True'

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

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function expectExpired(page: Page) {
  await expect(heading(page)).toHaveText("This link won't work")
  await expect(main(page)).toContainText(expired)
  await expect(sendAgain(page)).toBeVisible()
  // People arrive from an email, so the page says whose it is (BUG-3).
  await expect(page.getByRole('banner').getByRole('link', { name: 'Lotline' })).toBeVisible()
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  runSql("UPDATE users SET email_confirmed_at = NULL WHERE email = 'priya@example.com'")
})

test('a person joins, sends the email again and opens the new link', async ({ page }) => {
  execFileSync('bin/sample-admin', { cwd: root })
  runSql(
    `WITH line AS (
       INSERT INTO admin_actions (admin_id, action)
       SELECT id, 'invite' FROM users WHERE email = 'admin@example.com' RETURNING id
     )
     INSERT INTO invites (email, token_hash, admin_action_id, expires_at)
     SELECT 'invited@example.com', '${hash('invited')}', id, now() + interval '7 days' FROM line`,
  )
  await open(page, '/join?token=invited')
  await page.getByLabel('Display name').fill('Marcus Oyelaran')
  await page.getByLabel('Email').fill('marcus@example.com')
  await page.getByLabel('Password', { exact: true }).fill('correct horse battery')
  await page.getByLabel('Password again').fill('correct horse battery')
  await page.getByRole('button', { name: 'Create account' }).click()

  await expect(page).toHaveURL('/check-email')
  await expect(page).toHaveTitle('Check your email · Lotline')
  await expect(heading(page)).toHaveText('Check your email')
  await expect(main(page)).toContainText(
    'We sent a link to marcus@example.com. Open it within 24 hours to confirm your email.',
  )
  await expect(page.getByRole('banner').getByRole('link', { name: 'Lotline' })).toBeVisible()
  expect(emails()).toBe(1)
  await checkScreens(page)

  await page.waitForLoadState('networkidle')
  await sendAgain(page).click()
  await expect(status(page)).toHaveText(sentAgain)
  expect(emails()).toBe(2)
  await checkScreens(page)

  await page.goto(sendNewest('second'))
  await expect(page).toHaveURL('/?email=confirmed')
  await expect(status(page)).toHaveText(confirmed)
  await expect(main(page).getByRole('link', { name: 'Sign in' })).toHaveCount(0)
  await checkScreens(page)

  // There is nothing left to confirm.
  await page.goto('/check-email')
  await expect(page).toHaveURL('/')
  await expect(status(page)).toHaveCount(0)
})

test('a browser with no session confirms the email and is offered sign-in', async ({ page }) => {
  await page.goto(addLink('no-session'))
  await expect(page).toHaveURL('/?email=confirmed')
  await expect(status(page)).toHaveText(confirmed)
  expect(isConfirmed()).toBe(true)
  await checkScreens(page)
  await main(page).getByRole('link', { name: 'Sign in' }).click()
  await expect(page).toHaveURL('/sign-in')
})

test('a used link shows the expired page, and Send again emails one that works', async ({
  page,
  context,
  baseURL,
}) => {
  const link = addLink('twice')
  await page.goto(link)
  await expect(page).toHaveURL('/?email=confirmed')
  await open(page, link)
  await expectExpired(page)
  await expect(page).toHaveTitle('Confirm your email · Lotline')
  await checkScreens(page)

  // The same for someone signed in.
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, link)
  await expectExpired(page)
  await sendAgain(page).click()
  await expect(main(page)).toContainText(asked)
  expect(emails()).toBe(1)
  await page.goto(sendNewest('third'))
  await expect(status(page)).toHaveText(confirmed)
})

test('an old link and a made-up one look the same, and neither shows an address', async ({
  page,
}) => {
  const screens: (string | null)[] = []
  for (const [link, sent] of [
    ['/confirm-email?token=made-up', 0],
    [`/confirm-email?token=${'a'.repeat(300)}`, 0],
    ['/confirm-email?token=one&token=two', 0],
    ['/confirm-email', 0],
    [addLink('old', '0 seconds'), 1],
  ] as const) {
    await open(page, link)
    await expectExpired(page)
    await sendAgain(page).click()
    await expect(heading(page)).toHaveText('Check your email')
    await expect(main(page)).toContainText(asked)
    await expect(main(page)).not.toContainText('priya@example.com')
    screens.push(await main(page).textContent())
    expect(emails()).toBe(sent)
  }
  expect(new Set(screens).size).toBe(1)
  expect(isConfirmed()).toBe(false)
  await checkScreens(page)
})

test('a failure shows the shared message, and trying again works', async ({ page }) => {
  const link = addLink('no-answer')
  await page.route('**/api/email-confirmations/**', (route) => route.abort())
  await page.goto(link)
  await expect(alert(page)).toHaveText(failed)
  await checkScreens(page)
  await page.unroute('**/api/email-confirmations/**')
  await main(page).getByRole('button', { name: 'Try again' }).click()
  await expect(page).toHaveURL('/?email=confirmed')

  await open(page, link)
  await page.route('**/api/email-confirmations/**', (route) => route.abort())
  await sendAgain(page).click()
  await expect(alert(page)).toHaveText(failed)
  await page.unroute('**/api/email-confirmations/**')
  await sendAgain(page).click()
  await expect(main(page)).toContainText(asked)
  await expect(alert(page)).toHaveCount(0)
})

test('the check-email page is for someone signed in, and limits Send again', async ({
  page,
  context,
  baseURL,
}) => {
  await page.goto('/check-email')
  await expect(page).toHaveURL('/sign-in')

  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/check-email')
  for (let time = 1; time <= 5; time++) {
    await sendAgain(page).click()
    await expect(status(page)).toHaveText(sentAgain)
    await expect.poll(emails).toBe(time)
  }
  await sendAgain(page).click()
  await expect(alert(page)).toHaveText("You've asked for 5 links in an hour. Try again later.")
  await expect(status(page)).toHaveCount(0)
  expect(emails()).toBe(5)
})

test('the browse page says confirmed only when it is true', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto('/?email=confirmed')
  await expect(heading(page)).toBeVisible()
  await expect(status(page)).toHaveCount(0)
})

test('the shared notice says to confirm, and sends the link again', async ({ page }) => {
  test.setTimeout(180_000)
  const parts = await startParts()
  try {
    let csrfToken: string | undefined
    await page.route('**/api/email-confirmations', (route) => {
      csrfToken = route.request().headers()['x-csrf-token']
      return route.fulfill({ status: 204 })
    })
    await open(page, `${parts.url}/confirm-email`)
    await expect(status(page)).toHaveText('Confirm your email to bid or sell.')
    await checkScreens(page)
    await sendAgain(page).click()
    await expect(main(page)).toContainText(sentAgain)
    expect(csrfToken).toBe("the-session's-own")
    await checkScreens(page)
  } finally {
    await parts.stop()
  }
})
