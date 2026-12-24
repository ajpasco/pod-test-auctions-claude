import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const root = new URL('../../', import.meta.url).pathname
const failed = "That didn't go through. Try again."
const badName = 'Use 2 to 30 letters, numbers or spaces.'
const badEmail = 'Enter an email like name@example.com.'
const badPassword = 'Use at least 12 characters.'
const noMatch = "The passwords don't match."
const nameTaken = 'That name is taken. Try another.'
const emailTaken = 'That email already has an account. Sign in instead.'
const expired = 'This invite link has been used or has expired. Ask for a new one.'

const labels = ['Display name', 'Email', 'Password', 'Password again'] as const
const good = ['Marcus Oyelaran', 'marcus@example.com', 'correct horse battery', 'correct horse battery']

const field = (page: Page, label: string) => page.getByLabel(label, { exact: true })
const button = (page: Page) => page.getByRole('button', { name: 'Create account' })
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

const accounts = () => Number(runSql('SELECT count(*) FROM users'))

/** Makes an invite whose email has gone out, and returns the address of its link. */
function invite(token: string, lasts = '7 days') {
  const hash = createHash('sha256').update(token).digest('hex')
  runSql(
    `WITH line AS (
       INSERT INTO admin_actions (admin_id, action)
       SELECT id, 'invite' FROM users WHERE email = 'admin@example.com' RETURNING id
     )
     INSERT INTO invites (email, token_hash, admin_action_id, expires_at)
     SELECT 'invited@example.com', '${hash}', id, now() + interval '${lasts}' FROM line`,
  )
  return `/join?token=${token}`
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

async function open(page: Page, link: string) {
  await page.goto(link)
  await page.waitForLoadState('networkidle')
}

async function send(page: Page, values: readonly string[]) {
  for (const [index, label] of labels.entries()) await field(page, label).fill(values[index])
  await button(page).click()
}

/** Each field shows its message, or none, and keeps what was typed. */
async function expectErrors(page: Page, values: readonly string[], errors: (string | undefined)[]) {
  for (const [index, label] of labels.entries()) {
    const error = errors[index]
    if (error) {
      await expect(field(page, label)).toHaveAttribute('aria-invalid', 'true')
      await expect(field(page, label)).toHaveAccessibleDescription(error)
    } else {
      await expect(field(page, label)).not.toHaveAttribute('aria-invalid', 'true')
    }
    await expect(field(page, label)).toHaveValue(values[index])
  }
}

async function expectExpired(page: Page) {
  await expect(page.getByRole('heading', { level: 1 })).toHaveText("This link won't work")
  await expect(page.getByRole('main').getByText(expired)).toBeVisible()
  await expect(button(page)).toHaveCount(0)
  // People arrive from an email, so the page says whose it is (BUG-3).
  await expect(page.getByRole('banner').getByRole('link', { name: 'Lotline' })).toBeVisible()
}

test.beforeEach(() => {
  truncate('users CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test('an invited person creates an account and is signed in', async ({ page, context }) => {
  const link = invite('good-link')
  await open(page, link)
  await expect(page).toHaveTitle('Join · Lotline')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Create your account')
  await expect(page.getByRole('link', { name: 'Lotline' })).toBeVisible()
  await expect(field(page, 'Display name')).toHaveAccessibleDescription(
    '2 to 30 letters, numbers or spaces. Everyone can see it.',
  )
  await expect(field(page, 'Password')).toHaveAccessibleDescription('At least 12 characters.')
  for (const [label, kind] of [
    ['Display name', 'nickname'],
    ['Email', 'email'],
    ['Password', 'new-password'],
    ['Password again', 'new-password'],
  ]) {
    await expect(field(page, label)).toHaveAttribute('autocomplete', kind)
  }
  await checkScreens(page)

  await send(page, good)
  await expect(page).toHaveURL('/check-email')
  await expect(profileMenu(page)).toHaveAccessibleName('Profile menu, Marcus Oyelaran')

  // The link is used, whoever opens it next.
  await context.clearCookies()
  await open(page, link)
  await expectExpired(page)
})

test('each field shows its message and the others keep their text', async ({ page }) => {
  await open(page, invite('wrong-fields'))
  const before = accounts()
  const empty = ['', '', '', '']
  await send(page, empty)
  await expectErrors(page, empty, [badName, badEmail, badPassword, noMatch])

  const wrong = ['Anne-Marie', 'priya@example', 'short', 'shor']
  await send(page, wrong)
  await expectErrors(page, wrong, [badName, badEmail, badPassword, noMatch])
  await checkScreens(page)

  for (const [index, error] of [badName, badEmail, undefined, noMatch].entries()) {
    if (!error) continue
    const values = good.with(index, wrong[index])
    await send(page, values)
    await expectErrors(page, values, labels.map((_, place) => (place === index ? error : undefined)))
  }

  const taken = ['PRIYA raman', 'THEO@example.com', good[2], good[3]]
  await send(page, taken)
  await expectErrors(page, taken, [nameTaken, emailTaken, undefined, undefined])
  expect(accounts()).toBe(before)

  // None of that used the invite up.
  await send(page, good)
  await expect(page).toHaveURL('/check-email')
  expect(accounts()).toBe(before + 1)
})

test('an expired, made-up or missing token shows the expired page', async ({ page }) => {
  for (const link of [
    invite('old-link', '0 seconds'),
    '/join?token=made-up',
    `/join?token=${'a'.repeat(300)}`,
    '/join?token=one&token=two',
    '/join?token=',
    '/join',
  ]) {
    await open(page, link)
    await expectExpired(page)
  }
  await checkScreens(page)
  await page.getByRole('main').getByRole('link', { name: 'Browse auctions' }).click()
  await expect(page).toHaveURL('/')
})

test('a link used while the form was open shows the expired page', async ({ page }) => {
  await open(page, invite('shared-link'))
  runSql('UPDATE invites SET used_at = now(), email = NULL')
  const before = accounts()
  await send(page, good)
  await expectExpired(page)
  expect(accounts()).toBe(before)
})

test('joining that fails shows the shared message and keeps what was typed', async ({ page }) => {
  await open(page, invite('no-answer'))
  await page.route('**/api/sign-up', (route) => route.abort())
  await send(page, good)
  await expect(page.getByRole('main').getByRole('alert')).toHaveText(failed)
  await expectErrors(page, good, [])
  await expect(button(page)).toBeEnabled()
})

test('someone signed in goes to the browse page, and the invite stays unused', async ({
  page,
  context,
  baseURL,
}) => {
  const link = invite('second-account')
  await open(page, link)
  await signIn(context, baseURL!, 'priya@example.com')
  // A form left open from before signing in.
  await send(page, good)
  await expect(page).toHaveURL('/')
  await expect(profileMenu(page)).toHaveAccessibleName('Profile menu, Priya Raman')
  await page.goto(link)
  await expect(page).toHaveURL('/')
  expect(runSql('SELECT count(*) FROM invites WHERE used_at IS NULL')).toBe('1')
})
