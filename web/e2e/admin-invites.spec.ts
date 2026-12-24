import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const root = new URL('../../', import.meta.url).pathname
const failed = "That didn't go through. Try again."
const badEmail = 'Enter an email like name@example.com.'
const hasAccount = 'That person already has an account.'
const tooMany = "You've sent 20 invites today. Try again tomorrow."

const email = (page: Page) => page.getByLabel('Email')
const button = (page: Page) => page.getByRole('button', { name: 'Send invite' })
const status = (page: Page) => page.getByRole('main').getByRole('status')
const alert = (page: Page) => page.getByRole('main').getByRole('alert')
const heading = (page: Page) => page.getByRole('heading', { name: 'Invite a person' })
const profileMenu = (page: Page) => page.getByRole('button', { name: 'Profile menu' })
const menu = (page: Page) => page.getByRole('navigation', { name: 'Menu' })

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

const invites = () => Number(runSql('SELECT count(*) FROM invites'))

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

async function openInvites(page: Page) {
  await page.goto('/admin/invites')
  await page.waitForLoadState('networkidle')
}

async function send(page: Page, typed: string) {
  await email(page).fill(typed)
  await button(page).click()
}

test.beforeAll(() => {
  // An account left by another test can have the sample admin's name.
  truncate('users CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test.beforeEach(() => {
  // Invites of an earlier run would still count.
  truncate('notifications, invites, rate_limits')
})

test('an admin opens the admin pages from the profile menu and invites a person', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await page.goto('/')
  await page.waitForLoadState('networkidle')
  await profileMenu(page).click()
  await menu(page).getByRole('link', { name: 'Admin pages' }).click()
  await expect(page).toHaveURL('/admin/invites')
  await expect(page).toHaveTitle('Invite a person · Lotline')
  await expect(heading(page)).toBeVisible()
  await expect(email(page)).toHaveAccessibleDescription('The link works once, for 7 days.')
  await page.waitForLoadState('networkidle')

  await send(page, 'marcus.oyelaran@example.com')
  await expect(status(page)).toHaveText('Invite sent to marcus.oyelaran@example.com.')
  await expect(alert(page)).toHaveCount(0)
  expect(invites()).toBe(1)
  await checkScreens(page)
})

test('the admin pages have their own header and menu', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await openInvites(page)
  const header = page.getByRole('banner')
  await expect(header).toHaveCount(1)
  await expect(header.getByRole('link', { name: 'Lotline admin' })).toBeVisible()
  const links = page.getByRole('navigation', { name: 'Admin' })
  const invitesLink = links.getByRole('link', { name: 'Invites' })
  await expect(invitesLink).toHaveAttribute('aria-current', 'page')

  await profileMenu(page).click()
  await expect(menu(page).getByRole('link', { name: 'Invites' })).toBeVisible()
  await expect(menu(page).getByRole('link').last()).toHaveText('Back to auctions')
  await expect(menu(page).getByRole('button', { name: 'Sign out' })).toBeVisible()
  await checkScreens(page)
  await page.keyboard.press('Escape')

  // On a phone the links are in the menu.
  await expect(links).toBeHidden()
  await page.getByRole('button', { name: 'Menu', exact: true }).click()
  await menu(page).getByRole('link', { name: 'Back to auctions' }).click()
  await expect(page).toHaveURL('/')
  await expect(page.getByRole('link', { name: 'Lotline', exact: true })).toBeVisible()
})

test('a refused invite says why and keeps what was typed', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await openInvites(page)
  for (const [typed, message] of [
    ['', badEmail],
    ['marcus@', badEmail],
    ['PRIYA@example.com', hasAccount],
  ]) {
    await send(page, typed)
    await expect(email(page)).toHaveAttribute('aria-invalid', 'true')
    await expect(email(page)).toHaveAccessibleDescription(new RegExp(`^${message}`))
    await expect(email(page)).toHaveValue(typed)
    await expect(status(page)).toHaveCount(0)
  }
  expect(invites()).toBe(0)
  await checkScreens(page)

  // The message goes once the email is right.
  await send(page, 'marcus.oyelaran@example.com')
  await expect(status(page)).toBeVisible()
  await expect(email(page)).not.toHaveAttribute('aria-invalid', 'true')
})

test('the 21st invite in a day is refused', async ({ page, context, baseURL }) => {
  runSql(
    `WITH lines AS (
       INSERT INTO admin_actions (admin_id, action)
       SELECT users.id, 'invite' FROM users, generate_series(1, 19)
       WHERE email = 'admin@example.com' RETURNING id
     )
     INSERT INTO invites (email, admin_action_id, expires_at)
     SELECT 'guest' || id || '@example.com', id, now() + interval '7 days' FROM lines`,
  )
  await signIn(context, baseURL!, 'admin@example.com')
  await openInvites(page)
  await send(page, 'guest20@example.com')
  await expect(status(page)).toHaveText('Invite sent to guest20@example.com.')
  await send(page, 'guest21@example.com')
  await expect(alert(page)).toHaveText(tooMany)
  await expect(status(page)).toHaveCount(0)
  await expect(email(page)).toHaveValue('guest21@example.com')
  expect(invites()).toBe(20)
  await checkScreens(page)
})

test('an invite that fails shows the shared message and keeps what was typed', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'admin@example.com')
  await openInvites(page)
  await page.route('**/api/admin/invites', (route) => route.abort())
  await send(page, 'marcus.oyelaran@example.com')
  await expect(alert(page)).toHaveText(failed)
  await expect(email(page)).toHaveValue('marcus.oyelaran@example.com')
  await expect(button(page)).toBeEnabled()
})

test('a visitor and an ordinary user are refused', async ({ page, context, baseURL }) => {
  for (const person of [undefined, 'priya@example.com']) {
    if (person) await signIn(context, baseURL!, person)
    expect((await page.goto('/admin/invites'))?.status()).toBe(404)
    await expect(heading(page)).toHaveCount(0)
    await expect(page.getByRole('banner')).toHaveCount(1)
    await expect(page.getByRole('link', { name: 'Lotline admin' })).toHaveCount(0)
  }
  await page.goto('/')
  await page.waitForLoadState('networkidle')
  await profileMenu(page).click()
  await expect(menu(page)).toBeVisible()
  await expect(menu(page).getByRole('link', { name: 'Admin pages' })).toHaveCount(0)
  expect(invites()).toBe(0)
})
