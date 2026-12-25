import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData } from './support/session.ts'

const seven = ['Watches', 'Cameras', 'Design', 'Fashion', 'Cars', 'Music', 'Other']
const noMatch = 'No auctions match. Try fewer words or another category.'

const main = (page: Page) => page.getByRole('main')
const titles = (page: Page) => main(page).getByRole('article').getByRole('heading')
const chips = (page: Page) => page.getByRole('group', { name: 'Category' }).getByRole('button')
const chip = (page: Page, name: string) => chips(page).filter({ hasText: new RegExp(`^${name}$`) })
const clearFilters = (page: Page) =>
  main(page).getByRole('button', { name: 'Clear filters' }).or(main(page).getByRole('link', { name: 'Clear filters' }))

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], { cwd: '../api' })
}

/** The page's own grey and its text colour, as the browser resolves them. */
async function colours(page: Page) {
  return page.evaluate(() => {
    const probe = document.createElement('div')
    document.body.append(probe)
    probe.style.color = 'var(--soft)'
    const soft = getComputedStyle(probe).color
    probe.style.color = 'var(--text)'
    const text = getComputedStyle(probe).color
    probe.remove()
    return { soft, text }
  })
}

/** Unselected chips are light grey with no border; the selected one is dark. */
async function expectChosen(page: Page, chosen: string) {
  const { soft, text } = await colours(page)
  for (const name of ['All items', ...seven]) {
    const button: Locator = chip(page, name)
    const pressed = name === chosen
    await expect(button).toHaveAttribute('aria-pressed', String(pressed))
    await expect(button).toHaveCSS('background-color', pressed ? text : soft)
    await expect(button).toHaveCSS('border-top-color', pressed ? text : soft)
  }
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('the category row starts with All items, then the seven, each with its icon', async ({ page }) => {
  await page.goto('/')
  await expect(chips(page)).toHaveText(['All items', ...seven])
  for (const each of await chips(page).all()) {
    await expect(each.locator('svg')).toHaveCount(1)
    await expect(each.locator('svg')).toHaveAttribute('aria-hidden', 'true')
    await expect(each.locator('svg')).toBeVisible()
  }
  // Each icon is its own drawing.
  const drawings = await chips(page).locator('svg').evaluateAll((icons) => icons.map((icon) => icon.innerHTML))
  expect(new Set(drawings).size).toBe(8)
  await expectChosen(page, 'All items')
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    await expectChosen(page, 'All items')
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
})

test('Music brings the former Audio and Instruments lots', async ({ page }) => {
  await page.goto('/')
  await chip(page, 'Music').click()
  await expect(page).toHaveURL(/category=Music/)
  await expect(titles(page)).toHaveText(['1964 Gibson ES-335', 'Braun T3 pocket radio'])
  await expectChosen(page, 'Music')
  await chip(page, 'Design').click()
  await expect(titles(page)).toHaveText([
    'Eames lounge chair and ottoman',
    '1958 Hans Wegner Papa Bear chair and ottoman in the original wool',
    'Noguchi Akari floor lamp',
    'Signed abstract screen print, 1969',
  ])
  await expectChosen(page, 'Design')
})

test('Fashion starts empty, with Clear filters', async ({ page }) => {
  await page.goto('/')
  await chip(page, 'Fashion').click()
  await expect(page).toHaveURL(/category=Fashion/)
  await expect(main(page)).toContainText(noMatch)
  await expect(clearFilters(page)).toBeVisible()
  await expectChosen(page, 'Fashion')
  await clearFilters(page).click()
  await expect(page).toHaveURL(/\/$/)
  await expectChosen(page, 'All items')
})

// BUG-98: leaving a price field with nothing typed keeps the page you were on.
test('leaving an untouched price field keeps the page and the sort', async ({ page }) => {
  // 30 more live cameras, so there is a page 2.
  sql(
    'WITH lots AS (INSERT INTO listings (seller_id, lot_number, title, description, category, ' +
      'location, starting_price_cents, length_days, status, published_at) ' +
      "SELECT seller_id, 3000 + n, 'Extra camera ' || n, description, category, location, " +
      "starting_price_cents, length_days, 'published', now() FROM listings, " +
      'generate_series(1, 30) n WHERE lot_number = 1268 RETURNING id, lot_number), ' +
      'photos AS (INSERT INTO listing_photos (listing_id, position, upload_key, small_key, ' +
      "medium_key, large_key, checked_at) SELECT lots.id, 1, 'uploads/extra-' || lots.id, " +
      'small_key, medium_key, large_key, now() FROM lots, listing_photos JOIN listings leica ' +
      'ON leica.id = listing_id WHERE leica.lot_number = 1268) ' +
      'INSERT INTO auctions (listing_id, status, starts_at, ends_at, current_price_cents) ' +
      "SELECT id, 'live', now(), now() + interval '6 days' + lot_number * interval '1 second', " +
      '10000 FROM lots',
  )
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await page.goto('/?sort=most_bids&page=2')
    // At 390 the panel is the modal dialog and the page behind it takes no clicks (BUG-229), so
    // the field is left for the dialog's own heading.
    const away = width === 390
      ? page.getByRole('dialog', { name: 'Filters' }).getByRole('heading', { name: 'Filters' })
      : page.getByRole('heading', { level: 1 })
    await expect(titles(page).first()).toBeVisible()
    await page.getByRole('main').getByRole('button', { name: /^Filters/ }).click()
    await page.getByLabel('Lowest price').click()
    await away.click()
    // Give a navigation the time it would take.
    await page.waitForTimeout(1000)
    await expect(page).toHaveURL(/\/\?sort=most_bids&page=2$/)
    // Leaving the other one does nothing either.
    await page.getByLabel('Highest price').click()
    await away.click()
    await page.waitForTimeout(1000)
    await expect(page).toHaveURL(/\/\?sort=most_bids&page=2$/)
  }
})
