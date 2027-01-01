import { execFileSync } from 'node:child_process'
import type { Page } from '@playwright/test'
import { expect, test } from '@playwright/test'
import { FrontEnd, port } from './support/front-end.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const required = ['APP_HOST', 'API_HOST', 'API_INTERNAL_URL', 'SENTRY_DSN_WEB', 'RELEASE_COMMIT']

for (const name of required) {
  test(`the front end refuses to start without ${name}`, async () => {
    const frontEnd = new FrontEnd(port(3), { APP_ENV: undefined, [name]: undefined })
    const code = await frontEnd.exitCode()
    await frontEnd.stop()
    expect(code).toBeGreaterThan(0)
    expect(frontEnd.output).toContain(name)
    for (const other of required) {
      if (other !== name) expect(frontEnd.output).not.toContain(process.env[other])
    }
  })
}

test.describe('the Settings page', () => {
  const failed = "That didn't go through. Try again."
  const emails = [
    "I'm outbid",
    'A lot I follow ends within 1 hour',
    'I lose an auction',
    'My item goes unsold',
    'A payment is received',
    "A buyer doesn't pay",
  ]

  const box = (page: Page, name: string) => page.getByRole('checkbox', { name, exact: true })
  const save = (page: Page) => page.getByRole('button', { name: 'Save' })
  const status = (page: Page) => page.getByRole('main').getByRole('status')
  const alert = (page: Page) => page.getByRole('main').getByRole('alert')

  async function openSettings(page: Page) {
    await page.goto('/settings')
    await page.waitForLoadState('networkidle')
  }

  async function expectOff(page: Page, off: string[]) {
    for (const name of emails) {
      await expect(box(page, name)).toBeChecked({ checked: !off.includes(name) })
    }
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

  test.beforeEach(async ({ context, baseURL }) => {
    loadSampleData()
    const code =
      'import os, psycopg; psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)' +
      `.execute("UPDATE users SET emails_off = '{}'")`
    execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
    await signIn(context, baseURL!, 'priya@example.com')
  })

  test('opens from the profile menu, and what is turned off stays off', async ({ page }) => {
    await page.goto('/')
    await page.waitForLoadState('networkidle')
    await page.getByRole('button', { name: 'Profile menu' }).click()
    const menu = page.getByRole('navigation', { name: 'Menu' })
    await menu.getByRole('link', { name: 'Settings' }).click()
    await expect(page).toHaveURL('/settings')
    await expect(page).toHaveTitle('Settings · Lotline')
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Settings')
    await expect(page.getByRole('group', { name: 'Email me when' })).toBeVisible()
    await expect(page.getByRole('checkbox')).toHaveCount(emails.length)
    await expectOff(page, [])
    await expect(page.getByRole('main')).toContainText(
      'We always email you when you win, sell, or a listing is removed.',
    )
    await page.waitForLoadState('networkidle')

    const off = [emails[2], emails[3]]
    for (const name of off) await box(page, name).uncheck()
    await save(page).click()
    await expect(status(page)).toHaveText('Saved')
    await expect(alert(page)).toHaveCount(0)
    await checkScreens(page)

    // Once something else is ticked, the page no longer says it is saved.
    await box(page, emails[0]).uncheck()
    await expect(status(page)).toHaveCount(0)

    await page.reload()
    await expectOff(page, off)
  })

  test('the Back button shows what was saved', async ({ page }) => {
    await openSettings(page)
    await box(page, emails[4]).uncheck()
    await save(page).click()
    await expect(status(page)).toHaveText('Saved')
    await page.getByRole('link', { name: 'Lotline', exact: true }).click()
    await expect(page).toHaveURL('/')
    await page.goBack()
    await expect(page).toHaveURL('/settings')
    await expectOff(page, [emails[4]])
  })

  test('saving that fails shows the shared message and keeps the choices', async ({ page }) => {
    await openSettings(page)
    await page.route('**/api/email-settings', (route) => route.abort())
    const off = [emails[1], emails[5]]
    for (const name of off) await box(page, name).uncheck()
    await save(page).click()
    await expect(alert(page)).toHaveText(failed)
    await expect(status(page)).toHaveCount(0)
    await expectOff(page, off)
    await checkScreens(page)

    await page.unroute('**/api/email-settings')
    await save(page).click()
    await expect(status(page)).toHaveText('Saved')
    await expect(alert(page)).toHaveCount(0)
    await page.reload()
    await expectOff(page, off)
  })

  test('everything lines up on the left (BUG-4)', async ({ page }) => {
    await openSettings(page)
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      const { words, boxes, labels } = await page.evaluate(() => {
        const left = (node: Node) => {
          const range = document.createRange()
          range.selectNodeContents(node)
          return Math.round(range.getBoundingClientRect().left)
        }
        const all = (selector: string) => [...document.querySelectorAll(`main ${selector}`)]
        return {
          words: all('h1, main h2, main legend, main p').map(left),
          boxes: all('input').map((input) => Math.round(input.getBoundingClientRect().left)),
          labels: all('label').map((label) => left(label.lastChild!)),
        }
      })
      // The heading, the legend and the hint, then Delete account's heading and sentence.
      expect(words).toHaveLength(5)
      expect(new Set([...words, ...boxes]).size).toBe(1)
      expect(labels).toHaveLength(emails.length)
      expect(new Set(labels).size).toBe(1)
    }
  })

  test('a visitor is asked to sign in', async ({ page, context }) => {
    await context.clearCookies()
    await page.goto('/settings')
    await expect(page).toHaveURL(`/sign-in?next=${encodeURIComponent('/settings')}`)
  })
})
