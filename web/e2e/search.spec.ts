import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData } from './support/session.ts'

const noMatch = 'No auctions match. Try fewer words or another category.'

const main = (page: Page) => page.getByRole('main')
const cards = (page: Page) => main(page).getByRole('article')
const titles = (page: Page) => cards(page).getByRole('heading')
const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const header = (page: Page) => page.getByRole('banner')
const searchBox = (page: Page) => header(page).getByRole('searchbox')
const searchIcon = (page: Page) => header(page).getByRole('button', { name: 'Search', exact: true })
const chip = (page: Page, name: string) =>
  page.getByRole('group', { name: 'Category' }).getByRole('button', { name, exact: true })
const highest = (page: Page) => page.getByLabel('Highest price')
const clearFilters = (page: Page) => main(page).getByRole('link', { name: 'Clear filters' })

/** Screens are checked at 1280 and 390 wide, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], { cwd: '../api' })
}

async function search(page: Page, text: string) {
  await searchBox(page).fill(text)
  await searchBox(page).press('Enter')
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('the header has a search box from 741 pixels, and an icon that opens it below', async ({ page }) => {
  await page.goto('/')
  for (const width of [1280, 768, 741]) {
    await page.setViewportSize({ width, height: 800 })
    await expect(searchBox(page), `at ${width}`).toBeVisible()
    await expect(searchBox(page)).toHaveAttribute('placeholder', 'Search auctions')
    await expect(searchIcon(page), `at ${width}`).toBeHidden()
  }
  for (const width of [740, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await expect(searchBox(page), `at ${width}`).toBeHidden()
    await expect(searchIcon(page), `at ${width}`).toBeVisible()
  }
  await searchIcon(page).click()
  await expect(searchBox(page)).toBeVisible()
  await expect(searchBox(page)).toBeFocused()
  // Below the bar that holds the icon.
  const bar = (await searchIcon(page).boundingBox())!
  const box = (await searchBox(page).boundingBox())!
  expect(box.y).toBeGreaterThan(bar.y + bar.height)
  await search(page, 'hasselblad')
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await page.setViewportSize({ width: 1280, height: 800 })
})

test('a search looks in title, description, category, lot number and location', async ({ page }) => {
  await page.goto('/')
  await search(page, 'Hasselblad')
  await expect(page).toHaveURL(/q=Hasselblad/)
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await expect(heading(page)).toHaveText('1 auction')
  await expect(clearFilters(page)).toBeVisible()
  await expect(searchBox(page)).toHaveValue('Hasselblad')

  await search(page, 'chrome')
  await expect(titles(page)).toHaveText(['Leica M6 Classic'])
  await search(page, '1308')
  await expect(cards(page)).toHaveCount(1)
  await expect(cards(page)).toContainText('47 bids')
  await search(page, 'cameras')
  await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
  // Reload keeps the search.
  await page.reload()
  await expect(searchBox(page)).toHaveValue('cameras')
  await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
})

test('a search combines with the filters and keeps to the view', async ({ page }) => {
  await page.goto('/')
  await search(page, 'cameras')
  await expect(cards(page)).toHaveCount(2)
  await chip(page, 'Cameras').click()
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(page).toHaveURL(/q=cameras/)
  await page.getByRole('main').getByRole('button', { name: /^Filters/ }).click()
  await highest(page).fill('$2,600')
  await highest(page).press('Enter')
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await expect(heading(page)).toHaveText('1 auction')
  await checkScreens(page)

  // In Closed, the box says so (BUG-5), and the search keeps to closed lots.
  sql("UPDATE auctions SET status = 'sold', ends_at = now() - interval '1 hour', closed_at = now() WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1306)")
  await page.goto('/?show=closed')
  await expect(searchBox(page)).toHaveAttribute('placeholder', 'Search closed')
  await search(page, 'cameras')
  await expect(page).toHaveURL(/show=closed/)
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await search(page, 'leica')
  await expect(cards(page)).toHaveCount(0)
  await expect(main(page)).toContainText(noMatch)
  await page.goto('/?show=scheduled')
  await expect(searchBox(page)).toHaveAttribute('placeholder', 'Search scheduled')
  await search(page, 'masi')
  await expect(titles(page)).toHaveText(['1982 Masi Gran Criterium'])
})

test('with no match the text stays, and Clear filters clears the search too', async ({ page }) => {
  await page.goto('/')
  await search(page, 'chrome espresso machine')
  await expect(main(page)).toContainText(noMatch)
  await expect(cards(page)).toHaveCount(0)
  await expect(searchBox(page)).toHaveValue('chrome espresso machine')
  await checkScreens(page)
  // On a phone the open box still shows what was searched.
  await page.setViewportSize({ width: 390, height: 800 })
  await expect(searchBox(page)).toBeVisible()
  await expect(searchBox(page)).toHaveValue('chrome espresso machine')
  await page.setViewportSize({ width: 1280, height: 800 })

  await clearFilters(page).click()
  await expect(page).toHaveURL(/\/$/)
  await expect(cards(page)).toHaveCount(12)
  await expect(heading(page)).toHaveText('Live auctions')
  await expect(searchBox(page)).toHaveValue('')
})

test('odd text gives no error and lists nothing unexpected', async ({ page }) => {
  await page.goto('/')
  for (const text of ['%', "'; --", '"']) {
    await search(page, text)
    await expect(main(page)).toContainText(noMatch)
    await expect(searchBox(page)).toHaveValue(text)
  }
  await search(page, '   ')
  await expect(cards(page)).toHaveCount(12)
})

test('a search from another page opens the catalog', async ({ page }) => {
  // Not a lot's own address: its dialog is modal, so the header behind it takes no typing.
  await page.goto('/verify')
  await search(page, 'hasselblad')
  await expect(page).toHaveURL(/\/\?q=hasselblad$/)
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
})
