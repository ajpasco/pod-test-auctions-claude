// Create your account shows every message at once, as v-join-errors draws them (BUG-34: REQ-1
// AC2), and a password of the wrong length gives both limits (BUG-386).
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

const root = new URL('../../', import.meta.url).pathname
const nameTaken = 'That name is taken. Try another.'
const emailTaken = 'That email already has an account. Sign in instead.'
const badEmail = 'Enter an email like name@example.com.'
const bothLimits = 'Use 12 to 128 characters.'
const labels = ['Display name', 'Email', 'Password', 'Password again'] as const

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
function invite(token: string) {
  const hash = createHash('sha256').update(token).digest('hex')
  runSql(
    `WITH line AS (
       INSERT INTO admin_actions (admin_id, action)
       SELECT id, 'invite' FROM users WHERE email = 'admin@example.com' RETURNING id
     )
     INSERT INTO invites (email, token_hash, admin_action_id, expires_at)
     SELECT 'invited@example.com', '${hash}', id, now() + interval '7 days' FROM line`,
  )
  return `/join?token=${token}`
}

const field = (page: Page, label: string) => page.getByRole('main').getByLabel(label, { exact: true })

/**
 * Waits until React has attached the form's submit handler; a click before then would send the
 * plain HTML form instead.
 */
async function formReady(form: Locator) {
  const attached = (element: Element) =>
    Object.keys(element).some((key) => key.startsWith('__reactProps$'))
  await expect.poll(() => form.evaluate(attached)).toBe(true)
}

async function send(page: Page, values: readonly string[]) {
  for (const [index, label] of labels.entries()) await field(page, label).fill(values[index])
  await page.getByRole('main').getByRole('button', { name: 'Create account' }).click()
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

test.beforeEach(() => {
  truncate('users CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test('a taken name and a malformed email are told together', async ({ page }) => {
  await page.goto(invite('name-and-email'))
  await formReady(page.getByRole('main').locator('form'))
  const before = accounts()
  const typed = ['Priya Raman', 'priya@', 'correct horse battery', 'correct horse battery']
  await send(page, typed)
  await expectErrors(page, typed, [nameTaken, badEmail, undefined, undefined])
  expect(accounts()).toBe(before)
})

test('a taken email and a short password are told together', async ({ page }) => {
  await page.goto(invite('email-and-password'))
  await formReady(page.getByRole('main').locator('form'))
  const before = accounts()
  const typed = ['Marcus Oyelaran', 'priya@example.com', 'short', 'short']
  await send(page, typed)
  await expectErrors(page, typed, [undefined, emailTaken, bothLimits, undefined])
  // The same form then takes a right-length password and a free email.
  await field(page, 'Password').fill('correct horse battery')
  await field(page, 'Email').fill('marcus@example.com')
  await field(page, 'Password again').fill('correct horse battery')
  await page.getByRole('main').getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL('/check-email')
  expect(accounts()).toBe(before + 1)
})

test('a password of 129 characters gives both limits', async ({ page }) => {
  await page.goto(invite('long-password'))
  await formReady(page.getByRole('main').locator('form'))
  const long = 'a'.repeat(129)
  const typed = ['Marcus Oyelaran', 'marcus@example.com', long, long]
  await send(page, typed)
  await expectErrors(page, typed, [undefined, undefined, bothLimits, undefined])
})
