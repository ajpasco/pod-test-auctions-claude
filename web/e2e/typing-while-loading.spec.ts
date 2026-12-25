import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// BUG-111: what is typed while an earlier search or filter is loading stays when that one arrives.

const main = (page: Page) => page.getByRole('main')
const titles = (page: Page) => main(page).getByRole('article').getByRole('heading')
const searchBox = (page: Page) => page.getByRole('banner').getByRole('searchbox')
const chip = (page: Page, name: string) =>
  page.getByRole('group', { name: 'Category' }).getByRole('button', { name, exact: true })
const filters = (page: Page) => main(page).getByRole('button', { name: /^Filters/ })
const panel = (page: Page) => page.getByRole('dialog', { name: 'Filters' })
const highest = (page: Page) => page.getByLabel('Highest price')

/**
 * Holds back the page data for addresses that `matches` accepts until `release` is called, so that
 * an earlier choice arrives only after the user has typed again.
 */
async function holdBack(page: Page, matches: (url: URL) => boolean) {
  let release = () => {}
  const released = new Promise<void>((resolve) => (release = resolve))
  await page.route(
    (url) => url.pathname === '/' && matches(url),
    async (route) => {
      if (route.request().headers()['rsc'] !== '1') return route.continue()
      await released
      await route.continue()
    },
  )
  return release
}

test('text typed while a search loads stays when that search arrives', async ({ page }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  await page.goto('/')
  await expect(titles(page).first()).toBeVisible()
  const release = await holdBack(page, (url) => url.searchParams.get('q') === 'leica')
  await searchBox(page).fill('leica')
  await searchBox(page).press('Enter')
  await searchBox(page).fill('hassel')
  release()
  await expect(page).toHaveURL(/q=leica/)
  await expect(titles(page)).toHaveText(['Leica M6 Classic'])
  await expect(searchBox(page)).toHaveValue('hassel')

  // Sent while the earlier search still loads, the later one is the one that ends in the box.
  const second = await holdBack(page, (url) => url.searchParams.get('q') === '%')
  await searchBox(page).fill('%')
  await searchBox(page).press('Enter')
  await searchBox(page).fill('hasselblad')
  await searchBox(page).press('Enter')
  second()
  await expect(page).toHaveURL(/q=hasselblad/)
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await expect(searchBox(page)).toHaveValue('hasselblad')

  // With nothing typed since, the address still sets the box, as after Back.
  await page.goBack()
  await expect(page).toHaveURL(/q=leica/)
  await expect(searchBox(page)).toHaveValue('leica')
})

test('a price typed while a chip loads stays when the chip arrives', async ({ page }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  await page.goto('/')
  await expect(titles(page).first()).toBeVisible()
  const release = await holdBack(page, (url) => url.searchParams.get('category') === 'Cameras')
  await chip(page, 'Cameras').click()
  await filters(page).click()
  await highest(page).fill('$2,600')
  release()
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
  await expect(panel(page)).toBeVisible()
  await expect(highest(page)).toHaveValue('$2,600')
  await highest(page).press('Enter')
  await expect(page).toHaveURL(/highest=2600/)
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  // Applied, the panel closes as before, and shows the price when opened again.
  await expect(panel(page)).toHaveCount(0)
  await filters(page).click()
  await expect(highest(page)).toHaveValue('$2,600')

  // With nothing typed since, Back puts the fields back to what the address holds.
  await page.goBack()
  await expect(page).not.toHaveURL(/highest=/)
  await filters(page).click()
  await expect(highest(page)).toHaveValue('')
})
