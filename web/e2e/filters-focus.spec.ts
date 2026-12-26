import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// BUG-297: while the Filters panel is open, keyboard focus is never on a control the panel covers,
// going forward or back, at 390 and at 1280. The panel stays in place, with no pop-up, and what was
// typed in it, the price error included, is still there when it opens again.

const wrongPrices = 'Enter a lowest price below the highest.'

const main = (page: Page) => page.getByRole('main')
const filters = (page: Page) => main(page).getByRole('button', { name: /^Filters/ })
const panel = (page: Page) => page.getByRole('dialog', { name: 'Filters' })
const lowest = (page: Page) => page.getByLabel('Lowest price')
const highest = (page: Page) => page.getByLabel('Highest price')

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

async function open(page: Page, width: number) {
  await page.setViewportSize({ width, height: 800 })
  await page.goto('/')
  await filters(page).click()
  await expect(panel(page)).toBeVisible()
}

/**
 * Where focus is: inside the panel, on the page with the panel closed, or on a control under the
 * open panel, its 3-pixel outline and 2-pixel offset included.
 */
const focusPlace = (page: Page) =>
  page.evaluate(() => {
    const focused = document.activeElement
    const open = document.querySelector('dialog[open]')
    if (!focused || focused === document.body) return 'page'
    if (!open) return 'page'
    if (open.contains(focused)) return 'panel'
    const [a, b] = [open.getBoundingClientRect(), focused.getBoundingClientRect()]
    const ring = 5
    const covered =
      b.left - ring < a.right && a.left < b.right + ring && b.top - ring < a.bottom && a.top < b.bottom + ring
    return covered ? `covered: ${focused.outerHTML.slice(0, 120)}` : 'page'
  })

/** Presses the key until focus has gone round the page, checking focus after each press. */
async function walk(page: Page, key: 'Tab' | 'Shift+Tab') {
  const seen: string[] = []
  for (let step = 0; step < 200; step++) {
    await page.keyboard.press(key)
    seen.push(await focusPlace(page))
    if (await filters(page).evaluate((element) => element === document.activeElement)) break
  }
  return seen
}

for (const width of [390, 1280]) {
  test(`at ${width} wide Tab from Clear filters never lands under the panel`, async ({ page }) => {
    await open(page, width)
    await panel(page).getByRole('button', { name: 'Clear filters' }).focus()
    await page.keyboard.press('Tab')
    expect(await focusPlace(page)).toBe('page')
  })

  test(`at ${width} wide Tab round the page never lands under the panel`, async ({ page }) => {
    await open(page, width)
    await filters(page).focus()
    const seen = await walk(page, 'Tab')
    expect(seen.filter((place) => place.startsWith('covered')), 'focus under the panel').toEqual([])
    expect(seen, 'the walk passes through the panel').toContain('panel')
  })

  test(`at ${width} wide Shift+Tab back round the page never lands under the panel`, async ({ page }) => {
    await open(page, width)
    // As Safari leaves it after a click on Filters: focus on the page itself. Shift+Tab then starts
    // from the end of the page and comes back up through the lots and categories.
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
    const seen = await walk(page, 'Shift+Tab')
    expect(seen.filter((place) => place.startsWith('covered')), 'focus under the panel').toEqual([])
  })

  test(`at ${width} wide Tab inside the panel keeps it open`, async ({ page }) => {
    await open(page, width)
    await panel(page).getByLabel('Show').focus()
    for (const name of ['Lowest price', 'Highest price', 'Apply', 'Clear filters']) {
      await page.keyboard.press('Tab')
      expect(await focusPlace(page), name).toBe('panel')
    }
    await page.keyboard.press('Shift+Tab')
    await expect(panel(page).getByRole('button', { name: 'Apply' })).toBeFocused()
  })

  test(`at ${width} wide what was typed, and its error, are there when the panel opens again`, async ({
    page,
  }) => {
    await open(page, width)
    await lowest(page).fill('$3,000')
    await highest(page).fill('$2,600')
    await panel(page).getByRole('button', { name: 'Apply' }).click()
    await expect(panel(page).getByText(wrongPrices)).toBeVisible()
    await panel(page).getByRole('button', { name: 'Clear filters' }).focus()
    await page.keyboard.press('Tab')
    expect(await focusPlace(page)).toBe('page')
    if (await panel(page).count()) await filters(page).click()
    await filters(page).click()
    await expect(panel(page)).toBeVisible()
    expect(await panel(page).evaluate((element) => element.matches('dialog:modal')), 'not a modal').toBe(false)
    await expect(lowest(page)).toHaveValue('$3,000')
    await expect(highest(page)).toHaveValue('$2,600')
    await expect(panel(page).getByText(wrongPrices)).toBeVisible()
  })
}
