import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData } from './support/session.ts'

const wrongPrices = 'Enter a lowest price below the highest.'
const noMatch = 'No auctions match. Try fewer words or another category.'
const categories = ['All', 'Cars', 'Watches', 'Cameras', 'Furniture', 'Audio', 'Instruments', 'Lighting', 'Bicycles', 'Art', 'Other']

const main = (page: Page) => page.getByRole('main')
const cards = (page: Page) => main(page).getByRole('article')
const titles = (page: Page) => cards(page).getByRole('heading')
const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const chips = (page: Page) => page.getByRole('group', { name: 'Category' }).getByRole('button')
const chip = (page: Page, name: string) => chips(page).filter({ hasText: new RegExp(`^${name}$`) })
const show = (page: Page) => page.getByLabel('Show')
const sortBy = (page: Page) => page.getByLabel('Sort by')
const lowest = (page: Page) => page.getByLabel('Lowest price')
const highest = (page: Page) => page.getByLabel('Highest price')
const clearFilters = (page: Page) => main(page).getByRole('button', { name: 'Clear filters' }).or(main(page).getByRole('link', { name: 'Clear filters' }))
const pager = (page: Page) => page.getByRole('navigation', { name: 'Pages' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], { cwd: '../api' })
}

/** Adds live $100 cameras numbered from 3001, which end after the sample lots, with the Leica's photo. */
function addCameras(count: number) {
  sql(
    'WITH lots AS (INSERT INTO listings (seller_id, lot_number, title, description, category, ' +
      'location, starting_price_cents, length_days, status, published_at) ' +
      "SELECT seller_id, 3000 + n, 'Extra camera ' || n, description, category, location, " +
      "starting_price_cents, length_days, 'published', now() FROM listings, " +
      `generate_series(1, ${count}) n WHERE lot_number = 1268 RETURNING id, lot_number), ` +
      'photos AS (INSERT INTO listing_photos (listing_id, position, upload_key, small_key, ' +
      "medium_key, large_key, checked_at) SELECT lots.id, 1, 'uploads/extra-' || lots.id, " +
      'small_key, medium_key, large_key, now() FROM lots, listing_photos JOIN listings leica ' +
      'ON leica.id = listing_id WHERE leica.lot_number = 1268) ' +
      'INSERT INTO auctions (listing_id, status, starts_at, ends_at, current_price_cents) ' +
      "SELECT id, 'live', now(), now() + interval '6 days' + lot_number * interval '1 second', " +
      '10000 FROM lots',
  )
}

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

/** The two price fields sit side by side, with or without an error (BUG-5). */
async function expectPricesSideBySide(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    const [low, high] = [(await lowest(page).boundingBox())!, (await highest(page).boundingBox())!]
    expect(Math.abs(low.y - high.y), `at ${width}`).toBeLessThan(1)
    expect(high.x, `at ${width}`).toBeGreaterThan(low.x + low.width)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('everyone gets the same controls above the catalog', async ({ page }) => {
  await page.goto('/')
  await expect(chips(page)).toHaveText(categories)
  await expect(chip(page, 'All')).toHaveAttribute('aria-pressed', 'true')
  await expect(show(page).locator('option')).toHaveText(['Live', 'Ending soon', 'Scheduled', 'Closed'])
  await expect(sortBy(page).locator('option')).toHaveText(['Ending soon', 'Newest', 'Most bids', 'Lowest price', 'Highest price'])
  await expect(show(page)).toHaveValue('live')
  await expect(sortBy(page)).toHaveValue('ending_soon')
  await expect(lowest(page)).toHaveValue('')
  await expect(highest(page)).toHaveValue('')
  await expect(clearFilters(page)).toHaveCount(0)
  await expectPricesSideBySide(page)
  await checkScreens(page)
})

test('Cameras with a highest price of $2,600 leave only the Hasselblad', async ({ page }) => {
  await page.goto('/')
  await chip(page, 'Cameras').click()
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
  await highest(page).fill('$2,600')
  await highest(page).press('Enter')
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await expect(page).toHaveURL(/highest=2600/)
  await expect(heading(page)).toHaveText('1 auction')
  await expect(clearFilters(page)).toBeVisible()
  await expect(highest(page)).toHaveValue('$2,600')
  // The chosen category keeps its place in the row (BUG-5).
  await expect(chips(page)).toHaveText(categories)
  await expect(chip(page, 'Cameras')).toHaveAttribute('aria-pressed', 'true')
  await expect(chip(page, 'All')).toHaveAttribute('aria-pressed', 'false')
  await checkScreens(page)
})

test('each sort is the order the API gives, and the same on every load', async ({ page, request }) => {
  const labels = { ending_soon: 'Ending soon', newest: 'Newest', most_bids: 'Most bids', lowest_price: 'Lowest price', highest_price: 'Highest price' }
  await page.goto('/')
  for (const [sort, label] of Object.entries(labels)) {
    const { lots } = await (await request.get(`/api/lots?sort=${sort}`)).json()
    await sortBy(page).selectOption({ label })
    await expect(page).toHaveURL(sort === 'ending_soon' ? /\/$|sort=ending_soon/ : new RegExp(`sort=${sort}`))
    const order = lots.map((lot: { title: string }) => lot.title)
    await expect(titles(page)).toHaveText(order)
    await page.reload()
    await expect(titles(page)).toHaveText(order)
    await expect(sortBy(page)).toHaveValue(sort)
  }
})

test('each Show value lists only lots of that status', async ({ page }) => {
  sql("UPDATE auctions SET status = 'sold', ends_at = now() - interval '1 hour', closed_at = now() WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1302)")
  sql("UPDATE auctions SET status = 'cancelled', closed_at = now() WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1310)")
  await page.goto('/')
  await expect(cards(page)).toHaveCount(10)

  await show(page).selectOption({ label: 'Ending soon' })
  await expect(page).toHaveURL(/show=ending_soon/)
  await expect(titles(page)).toHaveText(['1971 Rolex Submariner 1680', 'Eames lounge chair and ottoman'])
  await expect(heading(page)).toHaveText('Ending soon')

  await show(page).selectOption({ label: 'Scheduled' })
  await expect(heading(page)).toHaveText('Scheduled auctions')
  await expect(titles(page)).toHaveText(['1982 Masi Gran Criterium'])
  // Its start, in place of a countdown, and its starting price.
  const scheduled = cards(page).first()
  await expect(scheduled).toContainText(/[A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d\d [AP]M/)
  await expect(scheduled).toContainText('$900')
  await expect(scheduled).toContainText('Starting price')
  await checkScreens(page)

  await show(page).selectOption({ label: 'Closed' })
  await expect(heading(page)).toHaveText('Closed auctions')
  // Ending soon first: the sample data's unsold paper lamp and sold Technics ended days ago, the
  // print ended an hour ago, and the Noguchi lamp was cancelled before its end.
  await expect(titles(page)).toHaveText([
    'Paper table lamp, 1970s',
    'Technics SL-1200 MK2',
    'Signed abstract screen print, 1969',
    'Noguchi Akari floor lamp',
  ])
  await expect(cards(page).filter({ hasText: 'Signed abstract screen print' })).toContainText('Sold')
  await expect(cards(page).filter({ hasText: 'Noguchi Akari' })).toContainText('Cancelled')
  await expect(cards(page).locator('time')).toHaveCount(0)
  await checkScreens(page)

  await show(page).selectOption({ label: 'Live' })
  await expect(heading(page)).toHaveText('Live auctions')
  await expect(cards(page)).toHaveCount(10)
})

test('wrong price bounds show the message, and the typed values and last results stay', async ({ page }) => {
  await page.goto('/?category=Cameras')
  await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
  for (const [low, high] of [['$3,000', '$2,600'], ['abc', ''], ['', 'abc']]) {
    await lowest(page).fill(low)
    await highest(page).fill(high)
    await highest(page).press('Enter')
    await expect(main(page).getByText(wrongPrices)).toBeVisible()
    await expect(lowest(page)).toHaveAttribute('aria-invalid', 'true')
    await expect(lowest(page)).toHaveValue(low)
    await expect(highest(page)).toHaveValue(high)
    await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
    await expect(page).toHaveURL(/\?category=Cameras$/)
  }
  await lowest(page).fill('$3,000')
  await highest(page).fill('$2,600')
  await highest(page).press('Enter')
  await expect(main(page).getByText(wrongPrices)).toBeVisible()
  await expectPricesSideBySide(page)
  await checkScreens(page)

  // Put right, the message goes.
  await highest(page).fill('')
  await highest(page).press('Enter')
  await expect(main(page).getByText(wrongPrices)).toHaveCount(0)
  await expect(page).toHaveURL(/lowest=3000/)
  await expect(lowest(page)).not.toHaveAttribute('aria-invalid')
})

test('a lowest price equal to the highest lists lots at exactly that price', async ({ page, request }) => {
  const { lots } = await (await request.get('/api/lots?category=Cameras')).json()
  const hasselblad = lots.find((lot: { title: string }) => lot.title === 'Hasselblad 500C/M')
  const dollars = hasselblad.price_cents / 100
  await page.goto(`/?lowest=${dollars}&highest=${dollars}`)
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
})

test('with no match the page says so, and Clear filters shows every live lot', async ({ page }) => {
  await page.goto('/')
  await chip(page, 'Cameras').click()
  await expect(cards(page)).toHaveCount(2)
  await lowest(page).fill('100000')
  await lowest(page).press('Enter')
  await expect(main(page)).toContainText(noMatch)
  await expect(cards(page)).toHaveCount(0)
  await checkScreens(page)
  await clearFilters(page).click()
  await expect(page).toHaveURL(/\/$/)
  await expect(cards(page)).toHaveCount(12)
  await expect(heading(page)).toHaveText('Live auctions')
  await expect(chip(page, 'All')).toHaveAttribute('aria-pressed', 'true')
  await expect(lowest(page)).toHaveValue('')
})

test('filters are kept on reload, Back and the next page', async ({ page }) => {
  addCameras(30)
  await page.goto('/')
  await chip(page, 'Cameras').click()
  await expect(heading(page)).toHaveText('32 auctions')
  await sortBy(page).selectOption({ label: 'Highest price' })
  await expect(page).toHaveURL(/sort=highest_price/)
  await expect(titles(page).first()).toHaveText(/Leica M6 Classic/)
  await expect(pager(page)).toContainText('Page 1 of 2')

  await pager(page).getByRole('link', { name: 'Next' }).click()
  await expect(pager(page)).toContainText('Page 2 of 2')
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(page).toHaveURL(/sort=highest_price/)
  await expect(cards(page)).toHaveCount(8)
  await expect(titles(page)).toHaveText(Array(8).fill(/^Extra camera/))

  await page.reload()
  await expect(pager(page)).toContainText('Page 2 of 2')
  await expect(chip(page, 'Cameras')).toHaveAttribute('aria-pressed', 'true')
  await expect(sortBy(page)).toHaveValue('highest_price')
  await expect(cards(page)).toHaveCount(8)

  await page.goBack()
  await expect(pager(page)).toContainText('Page 1 of 2')
  await expect(sortBy(page)).toHaveValue('highest_price')
  await expect(titles(page).first()).toHaveText('Leica M6 Classic')

  await page.goBack()
  await expect(sortBy(page)).toHaveValue('ending_soon')
  await expect(chip(page, 'Cameras')).toHaveAttribute('aria-pressed', 'true')
  await expect(heading(page)).toHaveText('32 auctions')

  await page.goBack()
  await expect(chip(page, 'All')).toHaveAttribute('aria-pressed', 'true')
  await expect(heading(page)).toHaveText('Live auctions')

  await page.goForward()
  await expect(chip(page, 'Cameras')).toHaveAttribute('aria-pressed', 'true')
  await expect(heading(page)).toHaveText('32 auctions')
})
