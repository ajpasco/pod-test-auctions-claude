import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// STR-85, BUG-230: Clear filters in the Filters panel empties the lowest and highest prices, removes
// "Enter a lowest price below the highest." and any Show value not yet applied, and closes the
// panel, even when the address does not change (REQ-28 AC3, REQ-6 AC2).

const wrongPrices = 'Enter a lowest price below the highest.'

const main = (page: Page) => page.getByRole('main')
const filters = (page: Page) => main(page).getByRole('button', { name: /^Filters/ })
const panel = (page: Page) => page.getByRole('dialog', { name: 'Filters' })
const show = (page: Page) => panel(page).getByLabel('Show')
const lowest = (page: Page) => panel(page).getByLabel('Lowest price')
const highest = (page: Page) => panel(page).getByLabel('Highest price')
const clear = (page: Page) => panel(page).getByRole('button', { name: 'Clear filters' })

async function openFilters(page: Page) {
  await filters(page).click()
  await expect(panel(page)).toBeVisible()
}

/** The panel is closed, and opens again with every field at its default and no message. */
async function clearedAndClosed(page: Page) {
  await expect(panel(page)).toHaveCount(0)
  await expect(filters(page)).toHaveAttribute('aria-expanded', 'false')
  await expect(filters(page)).toHaveText('Filters')
  await openFilters(page)
  await expect(show(page)).toHaveValue('live')
  await expect(lowest(page)).toHaveValue('')
  await expect(highest(page)).toHaveValue('')
  await expect(page.getByText(wrongPrices)).toHaveCount(0)
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('on the start page, 500 and 100, Apply, then Clear filters empties both, drops the message and closes', async ({
  page,
}) => {
  await page.goto('/')
  await openFilters(page)
  await lowest(page).fill('500')
  await highest(page).fill('100')
  await panel(page).getByRole('button', { name: 'Apply' }).click()
  await expect(panel(page).getByText(wrongPrices)).toBeVisible()

  await clear(page).click()
  await expect(page).toHaveURL(/\/$/)
  await clearedAndClosed(page)
})

test('a Show value picked but not applied goes back to its default on Clear filters', async ({ page }) => {
  await page.goto('/')
  await openFilters(page)
  await show(page).selectOption({ label: 'Ending soon' })
  await lowest(page).fill('200')
  await expect(show(page)).toHaveValue('ending_soon')

  await clear(page).click()
  await expect(page).toHaveURL(/\/$/)
  await clearedAndClosed(page)
})

test('Clear filters from an applied address clears the address, as before', async ({ page }) => {
  await page.goto('/?show=ending_soon&lowest=100&highest=20000')
  await expect(filters(page)).toHaveText('Filters · 3')
  await openFilters(page)
  await clear(page).click()
  await expect(page).not.toHaveURL(/show=|lowest=|highest=/)
  await clearedAndClosed(page)
})
