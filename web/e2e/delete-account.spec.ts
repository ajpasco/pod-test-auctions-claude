import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// An account with nothing left to settle, made for these tests, and the sample password.
const ROWAN = 'rowan@example.com'
const PASSWORD = 'sample-password'
const WRONG = "That password isn't right."
const shots = '../.pod/screenshots/STR-51'

const main = (page: Page) => page.getByRole('main')
const ask = (page: Page) => page.getByRole('dialog', { name: 'Delete your account?' })
const blocked = (page: Page) =>
  page.getByRole('dialog', { name: "You can't delete your account yet" })

/** Screens are checked at each width, in light and dark, and shot at 1280 and 390 in light. */
async function checkScreens(page: Page, name?: string) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
      if (name && colorScheme === 'light' && width !== 768) {
        await page.screenshot({
          path: `${shots}/${name}-${width === 1280 ? 'desktop' : 'phone'}.png`,
        })
      }
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

async function openDialog(page: Page) {
  await page.goto('/settings')
  await page.waitForLoadState('networkidle')
  await main(page).getByRole('button', { name: 'Delete account' }).click()
  await expect(ask(page)).toBeVisible()
}

/** Adds Rowan, who has never bid, sold or bought, beside the sample accounts. */
function addRowan() {
  const code =
    'import os, psycopg\n' +
    'from app.accounts.passwords import hash_password\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(\n' +
    '    "INSERT INTO users (email, display_name, password_hash, email_confirmed_at)"\n' +
    '    " VALUES (%s, %s, %s, now())",\n' +
    `    ("${ROWAN}", "Rowan Ashby", hash_password("${PASSWORD}")),\n` +
    ')'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  addRowan()
})

test('Settings offers Delete account, which says what is erased', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, ROWAN)
  await page.goto('/settings')
  await page.waitForLoadState('networkidle')
  await expect(main(page)).toContainText('Erases your name, email and password.')
  await checkScreens(page, 'after-settings')

  await main(page).getByRole('button', { name: 'Delete account' }).click()
  await expect(ask(page)).toContainText(
    'Your name, email and password are erased, and listings without bids are cancelled. Bids' +
      " stay in the public logs with nothing linking them to you. This can't be undone.",
  )
  await expect(ask(page).getByLabel('Password')).toBeFocused()
  await checkScreens(page, 'after-dialog')

  await ask(page).getByRole('button', { name: 'Keep account' }).click()
  await expect(ask(page)).toHaveCount(0)
  await expect(page).toHaveURL('/settings')
})

test('a wrong password is refused beside the field and keeps the account', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, ROWAN)
  await openDialog(page)
  const field = ask(page).getByLabel('Password')
  await field.fill('wrongpassword')
  await ask(page).getByRole('button', { name: 'Delete account' }).click()
  await expect(ask(page).getByText(WRONG)).toBeVisible()
  await expect(field).toHaveAttribute('aria-invalid', 'true')
  await expect(field).toHaveValue('wrongpassword')
  await checkScreens(page, 'after-wrong-password')

  await page.reload()
  await expect(main(page).getByRole('heading', { level: 1 })).toHaveText('Settings')
})

test('an account with something unsettled is told why, and can go to My bids', async ({
  page,
  context,
  baseURL,
}) => {
  // Priya won the Technics and has not paid for it.
  await signIn(context, baseURL!, 'priya@example.com')
  await openDialog(page)
  await ask(page).getByLabel('Password').fill(PASSWORD)
  await ask(page).getByRole('button', { name: 'Delete account' }).click()
  await expect(blocked(page)).toContainText(
    "You have 1 order to pay. Come back when they're settled.",
  )
  await checkScreens(page, 'after-blocked')

  await blocked(page).getByRole('link', { name: 'See My bids' }).click()
  await expect(page).toHaveURL('/my-bids')
})

test('deleting signs out this browser and every other one', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  await signIn(context, baseURL!, ROWAN)
  const other = await browser.newContext({ baseURL })
  await signIn(other, baseURL!, ROWAN)
  const otherPage = await other.newPage()
  await otherPage.goto('/settings')
  await expect(otherPage).toHaveURL('/settings')

  await openDialog(page)
  await ask(page).getByLabel('Password').fill(PASSWORD)
  await ask(page).getByRole('button', { name: 'Delete account' }).click()
  await expect(page).toHaveURL('/')
  await expect(page.getByRole('banner').getByRole('link', { name: 'Sign in' })).toBeVisible()
  await checkScreens(page, 'after-deleted')

  await otherPage.goto('/settings')
  await expect(otherPage).toHaveURL(/\/sign-in/)
  await other.close()

  // The address and password no longer sign in.
  await page.goto('/sign-in')
  await page.getByLabel('Email').fill(ROWAN)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('main').getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('main')).toContainText("That email and password don't match.")
})

test('a failed call shows the shared message and keeps what was typed', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, ROWAN)
  await openDialog(page)
  await page.route('**/api/account/delete', (route) => route.abort())
  await ask(page).getByLabel('Password').fill(PASSWORD)
  await ask(page).getByRole('button', { name: 'Delete account' }).click()
  await expect(ask(page)).toContainText("That didn't go through. Try again.")
  await expect(ask(page).getByLabel('Password')).toHaveValue(PASSWORD)
})
