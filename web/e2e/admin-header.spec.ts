import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// BUG-311: the admin header's Menu and account buttons sit at its right edge, as docs/mockup.html #a-menu
// draws them, at every width. The public header's end stays where it was.
const shots = new URL('../../.pod/screenshots/BUG-311/', import.meta.url).pathname

const header = (page: Page) => page.getByRole('banner')
const account = (page: Page) => header(page).getByRole('button', { name: /^Profile menu/ })
const menuButton = (page: Page) => header(page).getByRole('button', { name: 'Menu', exact: true })
const box = async (where: Locator) => (await where.boundingBox())!

/** Where the header's content ends: its right edge less its padding. */
const contentEnd = (page: Page) =>
  header(page).evaluate((element) => {
    const { right } = element.getBoundingClientRect()
    return right - parseFloat(getComputedStyle(element).paddingRight)
  })

async function open(page: Page, width: number, path: string) {
  await page.setViewportSize({ width, height: 800 })
  await page.goto(path)
  await page.waitForLoadState('networkidle')
}

test.beforeAll(() => {
  loadSampleData()
  execFileSync('../bin/sample-admin')
})

test('the admin Menu and account buttons sit at the right edge at 960, 740 and 390, as in a-menu', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'admin@example.com')
  for (const width of [1200, 961, 960, 740, 390]) {
    await open(page, width, '/admin/invites')
    const person = await box(account(page))
    expect(person.x + person.width, `at ${width}`).toBeCloseTo(await contentEnd(page), 0)
    if (width <= 960) {
      // Menu, the bell (REQ-23 AC1) and the account button come in a row, 8 pixels apart, on the logo's line.
      const [menu, logo] = [await box(menuButton(page)), await box(header(page).getByRole('link', { name: 'Lotline admin' }))]
      const ring = await box(header(page).getByRole('button', { name: /^Notifications/ }))
      expect(ring.x - (menu.x + menu.width), `at ${width}`).toBeCloseTo(8, 0)
      expect(person.x - (ring.x + ring.width), `at ${width}`).toBeCloseTo(8, 0)
      expect(menu.x, `at ${width}`).toBeGreaterThan(logo.x + logo.width)
      expect(Math.abs(menu.y + menu.height / 2 - (logo.y + logo.height / 2)), `at ${width}`).toBeLessThanOrEqual(1)
      await page.screenshot({ path: `${shots}after-admin-${width}.png` })
    }
    await checkScreen(page)
  }
})

test('the public header still ends at its right edge', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const width of [1200, 960, 740, 390]) {
    await open(page, width, '/')
    const person = await box(account(page))
    expect(person.x + person.width, `at ${width}`).toBeCloseTo(await contentEnd(page), 0)
  }
})
