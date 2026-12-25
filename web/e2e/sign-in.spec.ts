import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const failed = "That didn't go through. Try again."
const noMatch = "That email and password don't match."
const paused = 'Too many tries. Sign in again in 15 minutes, or reset your password.'
const password = 'sample-password'

const button = (page: Page) => page.getByRole('button', { name: 'Sign in' })
const alert = (page: Page) => page.getByRole('main').getByRole('alert')
const profileMenu = (page: Page) => page.getByRole('button', { name: 'Profile menu' })
const signInLink = (page: Page) => page.getByRole('banner').getByRole('link', { name: 'Sign in' })

async function openSignIn(page: Page) {
  await page.goto('/sign-in')
  await page.waitForLoadState('networkidle')
}

async function send(page: Page, email: string, typed: string) {
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(typed)
  await button(page).click()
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

/** Changes the tests' own database, for what only time would change. */
function runSql(statement: string) {
  const code = 'import os, psycopg, sys; psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

test.beforeAll(() => {
  loadSampleData()
  // Wrong passwords of an earlier run would still count.
  runSql('DELETE FROM rate_limits')
})

test('the right email and password lead to the browse page, signed in', async ({ page, context }) => {
  await page.goto('/')
  await signInLink(page).click()
  await expect(page).toHaveURL('/sign-in')
  await expect(page).toHaveTitle('Sign in · Lotline')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Sign in')
  await expect(page.getByLabel('Email')).toHaveAttribute('autocomplete', 'email')
  await expect(page.getByLabel('Password')).toHaveAttribute('autocomplete', 'current-password')
  await checkScreens(page)

  await send(page, 'priya@example.com', password)
  await expect(page).toHaveURL('/')
  await expect(profileMenu(page)).toHaveText(/^PR/)
  await expect(profileMenu(page)).toHaveAccessibleName('Profile menu, Priya Raman')
  await expect(signInLink(page)).toHaveCount(0)

  const cookie = (await context.cookies()).find(({ name }) => name === 'lotline_session')
  expect(cookie).toMatchObject({ httpOnly: true, secure: true, sameSite: 'Lax', path: '/' })

  // Someone signed in has nothing to do on the sign-in page.
  await page.goto('/sign-in')
  await expect(page).toHaveURL('/')
})

test("a visitor's phone menu lists Sign in last, and it opens the sign-in page", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 })
  await page.goto('/')
  await page.waitForLoadState('networkidle')
  await page.getByRole('button', { name: 'Menu', exact: true }).click()
  const menu = page.getByRole('navigation', { name: 'Menu' })
  await expect(menu.getByRole('link').last()).toHaveText('Sign in')
  await checkScreen(page)
  await menu.getByRole('link', { name: 'Sign in' }).click()
  await expect(page).toHaveURL('/sign-in')
  await expect(menu).toBeHidden()
})

test('a wrong password shows the message and keeps what was typed', async ({ page }) => {
  await openSignIn(page)
  await send(page, 'theo@example.com', 'wrong')
  await expect(alert(page)).toHaveText(noMatch)
  await expect(page.getByLabel('Email')).toHaveValue('theo@example.com')
  await expect(page.getByLabel('Password')).toHaveValue('wrong')
  await checkScreens(page)
  await page.getByLabel('Password').fill(password)
  await page.getByLabel('Password').press('Enter')
  await expect(page).toHaveURL('/')
  await expect(profileMenu(page)).toHaveText(/^TL/)
})

test('five wrong passwords pause sign-in for that email', async ({ page }) => {
  const email = `nobody-${Date.now()}@example.com`
  await openSignIn(page)
  for (let tries = 0; tries < 5; tries++) {
    const answered = page.waitForResponse('**/api/auth/sign-in')
    await send(page, email, 'wrong')
    await answered
    await expect(alert(page)).toHaveText(noMatch)
    await expect(button(page)).not.toHaveAttribute('aria-busy', 'true')
  }
  await button(page).click()
  await expect(alert(page)).toHaveText(paused)
  await expect(button(page)).toBeDisabled()
  await checkScreens(page)
  // Another email is not paused.
  await page.getByLabel('Email').fill('priya@example.com')
  await expect(alert(page)).toHaveCount(0)
  await expect(button(page)).toBeEnabled()
})

test('the sign-in button works again when the pause is over', async ({ page }) => {
  await page.clock.install()
  await page.route('**/api/auth/sign-in', (route) =>
    route.fulfill({ status: 429, json: { code: 'sign_in_paused', message: paused } }),
  )
  await openSignIn(page)
  await send(page, 'priya@example.com', password)
  await expect(alert(page)).toHaveText(paused)
  await expect(button(page)).toBeDisabled()
  await page.clock.runFor('14:30')
  await expect(button(page)).toBeDisabled()
  await page.clock.runFor('01:00')
  await expect(button(page)).toBeEnabled()
  await expect(alert(page)).toHaveCount(0)
})

test('a sign-in that fails shows the shared message and keeps what was typed', async ({ page }) => {
  await openSignIn(page)
  await page.route('**/api/auth/sign-in', (route) => route.abort())
  await send(page, 'priya@example.com', password)
  await expect(alert(page)).toHaveText(failed)
  await expect(page.getByLabel('Password')).toHaveValue(password)
  await expect(button(page)).toBeEnabled()
})

test('a page left open after signing in elsewhere goes to the browse page', async ({ page, context }) => {
  await openSignIn(page)
  await signIn(context, new URL(page.url()).origin, 'priya@example.com')
  await send(page, 'priya@example.com', password)
  await expect(page).toHaveURL('/')
  await expect(profileMenu(page)).toBeVisible()
})

test('signing out from the profile menu ends the session', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  const [old] = await context.cookies()
  await page.goto('/')
  await page.waitForLoadState('networkidle')

  const menu = page.getByRole('navigation', { name: 'Menu' })
  const signOut = menu.getByRole('button', { name: 'Sign out' })
  await profileMenu(page).focus()
  await page.keyboard.press('Enter')
  await expect(signOut).toBeVisible()
  // It is the last entry, one Tab for each.
  for (const entry of await menu.locator('a, button').all()) {
    await page.keyboard.press('Tab')
    await expect(entry).toBeFocused()
  }
  await expect(signOut).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(menu).toBeHidden()
  await expect(profileMenu(page)).toBeFocused()
  await page.keyboard.press('Enter')
  await checkScreens(page)

  // A failed sign-out says so, and the person is still signed in.
  await page.route('**/api/auth/sign-out', (route) => route.abort())
  await signOut.click()
  await expect(menu.getByRole('alert')).toHaveText(failed)
  await page.unroute('**/api/auth/sign-out')

  await signOut.click()
  await expect(signInLink(page)).toBeVisible()
  await expect(page).toHaveURL('/')
  await expect(profileMenu(page)).toHaveCount(0)
  expect(await context.cookies()).toEqual([])

  await context.addCookies([old])
  expect((await page.request.get('/api/me')).status()).toBe(401)
  await page.reload()
  await expect(signInLink(page)).toBeVisible()
})

test('a session 30 days old shows the page signed out', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'theo@example.com')
  await page.goto('/')
  await expect(profileMenu(page)).toBeVisible()
  runSql("UPDATE sessions SET expires_at = expires_at - interval '30 days'")

  expect((await page.request.get('/api/me')).status()).toBe(401)
  // The menu of a page still open leads to the signed-out page too.
  await profileMenu(page).click()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(signInLink(page)).toBeVisible()
  await expect(profileMenu(page)).toHaveCount(0)
})
