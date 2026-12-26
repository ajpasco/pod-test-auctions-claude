import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// BUG-292: Filters opens the panel hung from the button at every width, as #b-filter-error draws
// it: no pop-up and no Close button, the same small heading, and at 670 and below the two prices
// stack. BUG-231: Escape closes it wherever the focus is.

const wrongPrices = 'Enter a lowest price below the highest.'

const main = (page: Page) => page.getByRole('main')
const filters = (page: Page) => main(page).getByRole('button', { name: /^Filters/ })
const panel = (page: Page) => page.getByRole('dialog', { name: 'Filters' })
const lowest = (page: Page) => page.getByLabel('Lowest price')
const highest = (page: Page) => page.getByLabel('Highest price')
const box = async (locator: Locator) => (await locator.boundingBox())!

const headingSize = (page: Page) =>
  panel(page)
    .getByRole('heading', { name: 'Filters' })
    .evaluate((element) => getComputedStyle(element).fontSize)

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

/** Shows the price error, as b-filter-error draws it. */
async function wrong(page: Page) {
  await lowest(page).fill('$3,000')
  await highest(page).fill('$2,600')
  await panel(page).getByRole('button', { name: 'Apply' }).click()
  await expect(panel(page).getByText(wrongPrices)).toBeVisible()
}

for (const width of [390, 740, 1280]) {
  test(`at ${width} wide the panel hangs under Filters, with no pop-up, Close button or veil`, async ({ page }) => {
    await open(page, width)
    expect(await panel(page).evaluate((element) => element.matches('dialog:modal')), 'not a modal').toBe(false)
    const [hung, button] = [(await panel(page).boundingBox())!, (await filters(page).boundingBox())!]
    expect(hung.y, 'below the button').toBeGreaterThan(button.y + button.height - 1)
    expect(hung.y - (button.y + button.height), 'just below it').toBeLessThan(24)
    await expect(panel(page).getByRole('button', { name: 'Close' })).toHaveCount(0)
    // The page behind still takes clicks: nothing covers it.
    const heading = page.getByRole('heading', { level: 1 })
    const at = (await heading.boundingBox())!
    expect(
      await page.evaluate(
        ([x, y]) => document.elementFromPoint(x, y)?.closest('h1') !== null,
        [at.x + 4, at.y + at.height / 2],
      ),
      'the heading is not covered',
    ).toBe(true)
  })
}

test('the heading is the same small size at 390 as at 1280', async ({ page }) => {
  await open(page, 1280)
  const wide = await headingSize(page)
  await page.setViewportSize({ width: 390, height: 800 })
  await expect.poll(() => headingSize(page)).toBe(wide)
})

for (const withError of [false, true]) {
  const state = withError ? 'with the price error' : 'without an error'

  test(`at 390 wide the two prices stack, ${state}`, async ({ page }) => {
    await open(page, 390)
    if (withError) await wrong(page)
    const [low, high] = [await box(lowest(page)), await box(highest(page))]
    expect(Math.abs(low.x - high.x), 'left edges line up').toBeLessThan(2)
    expect(Math.abs(low.width - high.width), 'as wide as each other').toBeLessThan(2)
    expect(high.y, 'highest under lowest').toBeGreaterThan(low.y + low.height)
    if (withError) {
      // The message comes after both prices, as b-filter-error draws it.
      const message = (await panel(page).getByText(wrongPrices).boundingBox())!
      expect(message.y).toBeGreaterThan(high.y + high.height - 1)
    }
  })

  test(`at 1280 wide the two prices stay side by side, ${state}`, async ({ page }) => {
    await open(page, 1280)
    if (withError) await wrong(page)
    const [low, high] = [await box(lowest(page)), await box(highest(page))]
    expect(Math.abs(low.y - high.y), 'on one line').toBeLessThan(2)
    expect(high.x).toBeGreaterThan(low.x + low.width)
  })
}

for (const width of [390, 1280]) {
  test(`at ${width} wide Escape closes the panel with focus off the controls (BUG-231)`, async ({ page }) => {
    await open(page, width)
    // As Safari leaves it after a click on a button: focus on the page itself.
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur())
    expect(await page.evaluate(() => document.activeElement === document.body)).toBe(true)
    await page.keyboard.press('Escape')
    await expect(panel(page)).toHaveCount(0)
    await expect(filters(page)).toBeFocused()
    await expect(filters(page)).toHaveAttribute('aria-expanded', 'false')
  })
}
