import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const failed = "That didn't go through. Try again."
const onItsWay = 'If that email has an account, a reset link is on its way.'
const noMatch = "That email and password don't match."
const paused = 'Too many tries. Sign in again in 15 minutes, or reset your password.'
const email = 'priya@example.com'
const oldPassword = 'sample-password'
const newPassword = 'a new long password'

const main = (page: Page) => page.getByRole('main')
const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const status = (page: Page) => main(page).getByRole('status')
const alert = (page: Page) => main(page).getByRole('alert')
const field = (page: Page, label: string) => page.getByLabel(label, { exact: true })
const forgot = (page: Page) => main(page).getByRole('link', { name: 'Forgot password?' })
const emailMe = (page: Page) => main(page).getByRole('button', { name: 'Email me a link' })
const save = (page: Page) => main(page).getByRole('button', { name: 'Save password' })
const profileMenu = (page: Page) => page.getByRole('button', { name: 'Profile menu' })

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

/** How many reset emails have been asked for. */
const emails = () =>
  Number(runSql("SELECT count(*) FROM notifications WHERE kind = 'password_reset'"))

/** Makes a reset link for Priya whose email has gone out, and returns its address. */
function addLink(token: string, lasts = '1 hour') {
  runSql(
    `INSERT INTO account_tokens (kind, token_hash, user_id, expires_at)
     SELECT 'reset_password', '${hash(token)}', id, now() + interval '${lasts}'
     FROM users WHERE email = '${email}'`,
  )
  return `/reset-password?token=${token}`
}

/** Gives the newest link a known token, as the worker does when it sends the email. */
function sendNewest(token: string) {
  runSql(
    `UPDATE account_tokens SET token_hash = '${hash(token)}'
     WHERE id = (SELECT max(id) FROM account_tokens) AND token_hash IS NULL`,
  )
  return `/reset-password?token=${token}`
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
}

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function choose(page: Page, password: string, again = password) {
  await field(page, 'New password').fill(password)
  await field(page, 'New password again').fill(again)
  await save(page).click()
}

async function sendSignIn(page: Page, password: string) {
  await field(page, 'Email').fill(email)
  await field(page, 'Password').fill(password)
  await main(page).getByRole('button', { name: 'Sign in' }).click()
}

async function expectExpired(page: Page) {
  await expect(heading(page)).toHaveText('This link has expired')
  await expect(main(page)).toContainText('Reset links work once, for 1 hour.')
  await expect(main(page).getByRole('link', { name: 'Email me a new link' })).toBeVisible()
  // People arrive from an email, so the page says whose it is (BUG-3).
  await expect(page.getByRole('banner').getByRole('link', { name: 'Lotline' })).toBeVisible()
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

// The tests after these sign in with the sample password.
test.afterAll(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a person asks for a link, sets a password and signs in with it', async ({ page }) => {
  await open(page, '/sign-in')
  await checkScreens(page)
  await forgot(page).click()
  await expect(page).toHaveURL('/forgot-password')
  await expect(page).toHaveTitle('Reset your password · Lotline')
  await expect(heading(page)).toHaveText('Reset your password')
  await expect(field(page, 'Email')).toHaveAttribute('autocomplete', 'email')
  await page.waitForLoadState('networkidle')
  await field(page, 'Email').fill(email)
  await emailMe(page).click()
  await expect(status(page)).toHaveText(onItsWay)
  expect(emails()).toBe(1)
  await checkScreens(page)

  await open(page, sendNewest('first'))
  await expect(page).toHaveTitle('Choose a new password · Lotline')
  await expect(heading(page)).toHaveText('Choose a new password')
  await expect(main(page).getByRole('link', { name: 'Lotline' })).toBeVisible()
  await expect(field(page, 'New password')).toHaveAccessibleDescription('At least 12 characters.')
  for (const label of ['New password', 'New password again']) {
    await expect(field(page, label)).toHaveAttribute('type', 'password')
    await expect(field(page, label)).toHaveAttribute('autocomplete', 'new-password')
  }
  await checkScreens(page)
  await choose(page, newPassword)
  await expect(page).toHaveURL('/sign-in')

  await page.waitForLoadState('networkidle')
  await sendSignIn(page, oldPassword)
  await expect(alert(page)).toHaveText(noMatch)
  await sendSignIn(page, newPassword)
  await expect(page).toHaveURL('/')
  await expect(profileMenu(page)).toBeVisible()
})

test('an unknown email gets the same message, and a malformed one its own', async ({ page }) => {
  await open(page, '/forgot-password')
  await field(page, 'Email').fill('nobody@example.com')
  await emailMe(page).click()
  await expect(status(page)).toHaveText(onItsWay)
  expect(emails()).toBe(0)

  await field(page, 'Email').fill('nobody')
  await emailMe(page).click()
  await expect(field(page, 'Email')).toHaveAccessibleDescription(
    'Enter an email like name@example.com.',
  )
  await expect(field(page, 'Email')).toHaveValue('nobody')
  await expect(status(page)).toHaveCount(0)
  await expect(alert(page)).toHaveCount(0)
  await checkScreens(page)
})

test('a used, old or made-up link has expired, with a button for a new one', async ({ page }) => {
  const used = addLink('used')
  await open(page, used)
  await choose(page, newPassword)
  await expect(page).toHaveURL('/sign-in')
  for (const link of [
    used,
    addLink('old', '0 seconds'),
    '/reset-password?token=made-up',
    `/reset-password?token=${'a'.repeat(300)}`,
    '/reset-password?token=one&token=two',
    '/reset-password',
  ]) {
    await open(page, link)
    await expectExpired(page)
  }
  await checkScreens(page)
  await main(page).getByRole('link', { name: 'Email me a new link' }).click()
  await expect(page).toHaveURL('/forgot-password')
})

test('a link used while its form is open has expired when the form is sent', async ({ page }) => {
  await open(page, addLink('meanwhile'))
  runSql('UPDATE account_tokens SET used_at = now()')
  await choose(page, newPassword)
  await expectExpired(page)
})

test('wrong passwords show their messages, and the link still works', async ({ page }) => {
  await open(page, addLink('patient'))
  await choose(page, 'a'.repeat(11))
  await expect(field(page, 'New password')).toHaveAccessibleDescription(
    'Use at least 12 characters.',
  )
  await expect(field(page, 'New password again')).not.toHaveAttribute('aria-invalid', 'true')

  await choose(page, newPassword, 'something else')
  await expect(field(page, 'New password again')).toHaveAccessibleDescription(
    "The passwords don't match.",
  )
  await expect(field(page, 'New password')).not.toHaveAttribute('aria-invalid', 'true')
  await expect(field(page, 'New password')).toHaveValue(newPassword)
  await checkScreens(page)

  await choose(page, newPassword)
  await expect(page).toHaveURL('/sign-in')
})

test('a failure shows the shared message and keeps what was typed', async ({ page }) => {
  await page.route('**/api/password-resets**', (route) => route.abort())
  await page.route('**/api/password-resets/**', (route) => route.abort())
  await open(page, '/forgot-password')
  await field(page, 'Email').fill(email)
  await emailMe(page).click()
  await expect(alert(page)).toHaveText(failed)
  await expect(field(page, 'Email')).toHaveValue(email)

  await open(page, addLink('no-answer'))
  await choose(page, newPassword)
  await expect(alert(page)).toHaveText(failed)
  await expect(field(page, 'New password')).toHaveValue(newPassword)
  await expect(field(page, 'New password again')).toHaveValue(newPassword)
  await page.unrouteAll()
  await save(page).click()
  await expect(page).toHaveURL('/sign-in')
})

test('a reset during a sign-in pause lets the person in at once', async ({ page }) => {
  await open(page, '/sign-in')
  for (let tries = 0; tries < 5; tries++) {
    const answered = page.waitForResponse('**/api/auth/sign-in')
    await sendSignIn(page, 'wrong')
    await answered
    await expect(alert(page)).toHaveText(noMatch)
  }
  await sendSignIn(page, oldPassword)
  await expect(alert(page)).toHaveText(paused)
  await checkScreens(page)
  await forgot(page).click()
  await expect(page).toHaveURL('/forgot-password')

  await open(page, addLink('paused'))
  await choose(page, newPassword)
  await expect(page).toHaveURL('/sign-in')
  await page.waitForLoadState('networkidle')
  await sendSignIn(page, newPassword)
  await expect(page).toHaveURL('/')
  await expect(profileMenu(page)).toBeVisible()
})

test('someone signed in can ask for a link and reset, and is signed out', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, email)
  await open(page, '/forgot-password')
  await field(page, 'Email').fill(email)
  await emailMe(page).click()
  await expect(status(page)).toHaveText(onItsWay)
  await open(page, sendNewest('signed-in'))
  await choose(page, newPassword)
  await expect(page).toHaveURL('/sign-in')
  expect((await page.request.get('/api/me')).status()).toBe(401)
})
