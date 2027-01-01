// An admin sends an invite again after its answer was lost, and only one link works (BUG-31:
// REQ-1 AC1, REQ-11 AC1).
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

const root = new URL('../../', import.meta.url).pathname
const failed = "That didn't go through. Try again."
const expired = 'This invite link has been used or has expired. Ask for a new one.'
const retry = 'retry@example.com'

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

/** Gives the newest invite a known token, as the worker does when it sends the email. */
function sendNewest(token: string) {
  const hash = createHash('sha256').update(token).digest('hex')
  runSql(
    `UPDATE invites SET token_hash = '${hash}'
     WHERE id = (SELECT max(id) FROM invites) AND token_hash IS NULL`,
  )
  return `/join?token=${token}`
}

const main = (page: Page) => page.getByRole('main')
const field = (page: Page, label: string) => main(page).getByLabel(label, { exact: true })

/**
 * Waits until React has attached the form's submit handler; a click before then would send the
 * plain HTML form instead.
 */
async function formReady(form: Locator) {
  const attached = (element: Element) =>
    Object.keys(element).some((key) => key.startsWith('__reactProps$'))
  await expect.poll(() => form.evaluate(attached)).toBe(true)
}

test.beforeEach(() => {
  truncate('users CASCADE')
  truncate('notifications, invites, rate_limits')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test('an invite sent again after a lost answer admits one account', async ({
  page,
  context,
  browser,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await page.goto('/admin/invites')
  await formReady(main(page).locator('form'))

  // The first invite is saved, and its answer never reaches the page.
  let lose = true
  await page.route('**/api/admin/invites', async (route) => {
    if (!lose) return route.continue()
    lose = false
    await route.fetch()
    await route.abort()
  })
  await main(page).getByLabel('Email').fill(retry)
  await main(page).getByRole('button', { name: 'Send invite' }).click()
  await expect(main(page).getByRole('alert')).toHaveText(failed)
  const first = sendNewest('first-try')

  await main(page).getByRole('button', { name: 'Send invite' }).click()
  await expect(main(page).getByRole('status')).toHaveText(`Invite sent to ${retry}.`)
  const second = sendNewest('second-try')

  const visitor = await browser.newPage({ baseURL })
  const before = accounts()
  await visitor.goto(first)
  await expect(main(visitor).getByText(expired)).toBeVisible()

  await visitor.goto(second)
  await expect(visitor.getByRole('heading', { level: 1 })).toHaveText('Create your account')
  await formReady(main(visitor).locator('form'))
  const typed = ['Rita Tryagain', retry, 'correct horse battery', 'correct horse battery']
  for (const [index, label] of ['Display name', 'Email', 'Password', 'Password again'].entries()) {
    await field(visitor, label).fill(typed[index])
  }
  await main(visitor).getByRole('button', { name: 'Create account' }).click()
  await expect(visitor).toHaveURL('/check-email')
  expect(accounts()).toBe(before + 1)

  // Neither link makes a second account.
  await visitor.context().clearCookies()
  for (const link of [first, second]) {
    await visitor.goto(link)
    await expect(main(visitor).getByText(expired)).toBeVisible()
  }
  expect(accounts()).toBe(before + 1)
  await visitor.close()
})
