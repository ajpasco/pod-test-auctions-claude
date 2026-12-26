import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const wrongPrices = 'Enter a lowest price below the highest.'
const noMatch = 'No auctions match. Try fewer words or another category.'
const categories = ['All items', 'Watches', 'Cameras', 'Design', 'Fashion', 'Cars', 'Music', 'Other']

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
const filters = (page: Page) => main(page).getByRole('button', { name: /^Filters/ })
const panel = (page: Page) => page.getByRole('dialog', { name: 'Filters' })
const apply = (page: Page) => panel(page).getByRole('button', { name: 'Apply' })

/** Opens the Filters panel, which is closed when the page opens (REQ-28 AC7). */
async function openFilters(page: Page) {
  if ((await filters(page).getAttribute('aria-expanded')) !== 'true') await filters(page).click()
  await expect(panel(page)).toBeVisible()
}

/** Chooses a status in the panel and applies it. */
async function chooseShow(page: Page, label: string) {
  await openFilters(page)
  await show(page).selectOption({ label })
  await apply(page).click()
}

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

/** The two price fields sit side by side at 1280 (BUG-5), and at 390 the highest stacks under the
    lowest with their left edges lined up, as b-filter-error draws it (BUG-292). With or without an
    error. */
async function expectPricesSideBySide(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    const [low, high] = [(await lowest(page).boundingBox())!, (await highest(page).boundingBox())!]
    if (width === 1280) {
      expect(Math.abs(low.y - high.y), `at ${width}`).toBeLessThan(1)
      expect(high.x, `at ${width}`).toBeGreaterThan(low.x + low.width)
    } else {
      expect(Math.abs(low.x - high.x), `at ${width}: left edges lined up`).toBeLessThan(1)
      expect(high.y, `at ${width}: highest under lowest`).toBeGreaterThanOrEqual(low.y + low.height)
    }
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
  await expect(chip(page, 'All items')).toHaveAttribute('aria-pressed', 'true')
  await expect(clearFilters(page)).toHaveCount(0)
  await openFilters(page)
  await expect(show(page).locator('option')).toHaveText(['Live', 'Ending soon', 'Scheduled', 'Closed'])
  await expect(sortBy(page).locator('option')).toHaveText(['Ending soon', 'Newest', 'Most bids', 'Lowest price', 'Highest price'])
  await expect(show(page)).toHaveValue('live')
  await expect(sortBy(page)).toHaveValue('ending_soon')
  await expect(lowest(page)).toHaveValue('')
  await expect(highest(page)).toHaveValue('')
  await expectPricesSideBySide(page)
  await checkScreens(page)
})

test('Cameras with a highest price of $2,600 leave only the Hasselblad', async ({ page }) => {
  await page.goto('/')
  await chip(page, 'Cameras').click()
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
  await openFilters(page)
  await highest(page).fill('$2,600')
  await highest(page).press('Enter')
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await expect(page).toHaveURL(/highest=2600/)
  await expect(heading(page)).toHaveText('1 auction')
  await expect(clearFilters(page)).toBeVisible()
  await openFilters(page)
  await expect(highest(page)).toHaveValue('$2,600')
  // The chosen category keeps its place in the row (BUG-5).
  await expect(chips(page)).toHaveText(categories)
  await expect(chip(page, 'Cameras')).toHaveAttribute('aria-pressed', 'true')
  await expect(chip(page, 'All items')).toHaveAttribute('aria-pressed', 'false')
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

  await chooseShow(page, 'Ending soon')
  await expect(page).toHaveURL(/show=ending_soon/)
  await expect(titles(page)).toHaveText(['1971 Rolex Submariner 1680', 'Eames lounge chair and ottoman'])
  await expect(heading(page)).toHaveText('Ending soon')

  await chooseShow(page, 'Scheduled')
  await expect(heading(page)).toHaveText('Scheduled auctions')
  await expect(titles(page)).toHaveText(['1982 Masi Gran Criterium'])
  // Its start, in place of a countdown, and its starting price.
  const scheduled = cards(page).first()
  await expect(scheduled).toContainText(/[A-Z][a-z]{2} \d{1,2}, \d{1,2}:\d\d [AP]M/)
  await expect(scheduled).toContainText('$900')
  await expect(scheduled).toContainText('Starting price')
  await checkScreens(page)

  await chooseShow(page, 'Closed')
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

  await chooseShow(page, 'Live')
  await expect(heading(page)).toHaveText('Live auctions')
  await expect(cards(page)).toHaveCount(10)
})

test('wrong price bounds show the message, and the typed values and last results stay', async ({ page }) => {
  await page.goto('/?category=Cameras')
  await expect(titles(page)).toHaveText(['Leica M6 Classic', 'Hasselblad 500C/M'])
  await openFilters(page)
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
  await openFilters(page)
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
  await openFilters(page)
  await lowest(page).fill('100000')
  await lowest(page).press('Enter')
  await expect(main(page)).toContainText(noMatch)
  await expect(cards(page)).toHaveCount(0)
  await checkScreens(page)
  await clearFilters(page).click()
  await expect(page).toHaveURL(/\/$/)
  await expect(cards(page)).toHaveCount(12)
  await expect(heading(page)).toHaveText('Live auctions')
  await expect(chip(page, 'All items')).toHaveAttribute('aria-pressed', 'true')
  await openFilters(page)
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
  await expect(chip(page, 'All items')).toHaveAttribute('aria-pressed', 'true')
  await expect(heading(page)).toHaveText('Live auctions')

  await page.goForward()
  await expect(chip(page, 'Cameras')).toHaveAttribute('aria-pressed', 'true')
  await expect(heading(page)).toHaveText('32 auctions')
})

// STR-67: the heading's line, the Filters panel and the sort menu (REQ-28).

const searchBox = (page: Page) => page.getByRole('banner').getByRole('searchbox')

/** The names of the controls above the catalog, closed and with the panel open. */
async function controlNames(page: Page) {
  const names = async () =>
    (await main(page).getByRole('button').or(main(page).getByRole('combobox')).or(main(page).getByRole('textbox'))
      .evaluateAll((all) => all.filter((one) => !one.closest('article')).map((one) =>
        one.getAttribute('aria-label') ?? (one as HTMLInputElement).labels?.[0]?.textContent ?? one.textContent)))
  const closed = await names()
  await openFilters(page)
  const open = await names()
  await page.keyboard.press('Escape')
  return { closed, open }
}

test('the heading line holds the live icon, Filters and Ending soon, with the panel closed', async ({ page }) => {
  await page.goto('/')
  await expect(heading(page)).toHaveText('Live auctions')
  // The icon is decorative: it has no name and is not read out.
  await expect(heading(page)).toHaveAccessibleName('Live auctions')
  const icon = heading(page).locator('svg')
  await expect(icon).toHaveCount(1)
  await expect(icon).toHaveAttribute('aria-hidden', 'true')
  const [title, mark] = [(await heading(page).getByText('Live auctions').boundingBox())!, (await icon.boundingBox())!]
  expect(mark.x, 'after the words').toBeGreaterThan(title.x + title.width - 1)
  expect(await icon.evaluate((svg) => getComputedStyle(svg).color)).toBe(
    await page.evaluate(() => {
      const probe = document.createElement('span')
      probe.style.color = 'var(--brand)'
      document.body.append(probe)
      const colour = getComputedStyle(probe).color
      probe.remove()
      return colour
    }),
  )

  await expect(filters(page)).toHaveText('Filters')
  await expect(filters(page).locator('svg')).toHaveCount(1)
  await expect(filters(page)).toHaveAttribute('aria-expanded', 'false')
  await expect(panel(page)).toHaveCount(0)
  await expect(sortBy(page)).toHaveValue('ending_soon')
  await expect(sortBy(page).locator('option')).toHaveText(['Ending soon', 'Newest', 'Most bids', 'Lowest price', 'Highest price'])
  // One line: the heading at the left, Filters and the sort menu at the right.
  const [line, button, sort] = [
    (await heading(page).boundingBox())!,
    (await filters(page).boundingBox())!,
    (await sortBy(page).boundingBox())!,
  ]
  const middle = (box: { y: number; height: number }) => box.y + box.height / 2
  expect(Math.abs(middle(button) - middle(line))).toBeLessThan(12)
  expect(Math.abs(middle(sort) - middle(button))).toBeLessThan(4)
  expect(button.x).toBeGreaterThan(line.x + 300)
  expect(sort.x).toBeGreaterThan(button.x + button.width)
  // Above the category row.
  const row = (await page.getByRole('group', { name: 'Category' }).boundingBox())!
  expect(row.y).toBeGreaterThan(button.y + button.height - 1)
  await checkScreens(page)
})

test('Show Live and a lowest price of $100 are two filters; a chip is not counted', async ({ page, request }) => {
  const { lots } = await (await request.get('/api/lots?show=live&lowest_price_cents=10000')).json()
  await page.goto('/')
  await openFilters(page)
  await show(page).selectOption({ label: 'Live' })
  await lowest(page).fill('$100')
  await apply(page).click()
  await expect(page).toHaveURL(/show=live/)
  await expect(page).toHaveURL(/lowest=100/)
  await expect(titles(page)).toHaveText(lots.map((lot: { title: string }) => lot.title))
  await expect(filters(page)).toHaveText('Filters · 2')
  await expect(panel(page)).toHaveCount(0)

  await chip(page, 'Cameras').click()
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(chip(page, 'Cameras')).toHaveAttribute('aria-pressed', 'true')
  await expect(filters(page)).toHaveText('Filters · 2')
  await page.goto('/?category=Cameras')
  await expect(filters(page)).toHaveText('Filters')
})

test('Clear filters in the panel clears every panel filter', async ({ page }) => {
  await page.goto('/?show=ending_soon&lowest=100&highest=20000&sort=newest&category=Watches')
  await expect(filters(page)).toHaveText('Filters · 3')
  await openFilters(page)
  await panel(page).getByRole('button', { name: 'Clear filters' }).click()
  await expect(filters(page)).toHaveText('Filters')
  await expect(page).not.toHaveURL(/show=|lowest=|highest=/)
  await openFilters(page)
  await expect(show(page)).toHaveValue('live')
  await expect(lowest(page)).toHaveValue('')
  await expect(highest(page)).toHaveValue('')
})

test('a reload with filters in the address keeps the results and the count, with the panel closed', async ({ page }) => {
  await page.goto('/?category=Cameras&highest=2600&show=live')
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await expect(filters(page)).toHaveText('Filters · 2')
  await page.reload()
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  await expect(filters(page)).toHaveText('Filters · 2')
  await expect(filters(page)).toHaveAttribute('aria-expanded', 'false')
  await expect(panel(page)).toHaveCount(0)
})

test('at 390 wide Filters and the sort sit on one line under the heading, and the panel is full width', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 })
  await page.goto('/')
  const [line, button, sort] = [
    (await heading(page).boundingBox())!,
    (await filters(page).boundingBox())!,
    (await sortBy(page).boundingBox())!,
  ]
  expect(button.y).toBeGreaterThan(line.y + line.height - 1)
  expect(Math.abs(sort.y + sort.height / 2 - (button.y + button.height / 2))).toBeLessThan(4)
  await openFilters(page)
  const [box, content] = [(await panel(page).boundingBox())!, (await heading(page).boundingBox())!]
  expect(Math.abs(box.x - content.x)).toBeLessThan(2)
  expect(Math.abs(box.width - content.width)).toBeLessThan(2)
  await checkScreens(page)
  await page.setViewportSize({ width: 390, height: 800 })
  await lowest(page).focus()
  await page.keyboard.press('Escape')
  await expect(panel(page)).toHaveCount(0)
  await expect(filters(page)).toBeFocused()
  await expect(filters(page)).toHaveAttribute('aria-expanded', 'false')
})

test('a visitor and a signed-in user get the same controls on the Closed view', async ({ page, context, baseURL }) => {
  await page.goto('/?show=closed')
  await expect(heading(page)).toHaveText('Closed auctions')
  const visitor = await controlNames(page)
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto('/?show=closed')
  await expect(page.getByRole('link', { name: 'Sign in' })).toHaveCount(0)
  const member = await controlNames(page)
  expect(member).toEqual(visitor)
  expect(visitor.closed).toContain('Filters · 1')
  expect(visitor.open).toEqual(expect.arrayContaining(['Show', 'Lowest price', 'Highest price', 'Apply', 'Clear filters']))
})

// BUG-204: put right by clearing both prices, the message goes.
test('clearing both prices and applying takes the price message away', async ({ page }) => {
  await page.goto('/')
  await openFilters(page)
  await lowest(page).fill('500')
  await highest(page).fill('100')
  await apply(page).click()
  await expect(panel(page).getByText(wrongPrices)).toBeVisible()
  await lowest(page).fill('')
  await highest(page).fill('')
  await apply(page).click()
  await expect(main(page).getByText(wrongPrices)).toHaveCount(0)
  await expect(page).toHaveURL(/\/$/)
})

// BUG-205: a typed price, then a chip and a search, end as the last choice, in one address.
test('with a price typed, a chip and then a search each keep the other', async ({ page }) => {
  await page.goto('/')
  await openFilters(page)
  await lowest(page).fill('$100')
  await chip(page, 'Cameras').click()
  await expect(page).toHaveURL(/category=Cameras/)
  await searchBox(page).fill('hasselblad')
  await searchBox(page).press('Enter')
  await expect(page).toHaveURL(/q=hasselblad/)
  await expect(titles(page)).toHaveText(['Hasselblad 500C/M'])
  // Give a late navigation the time it would take.
  await page.waitForTimeout(1000)
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(page).toHaveURL(/q=hasselblad/)

  // A chip chosen while Apply is still being checked wins.
  await page.goto('/')
  await openFilters(page)
  await lowest(page).fill('$100')
  await apply(page).click()
  await chip(page, 'Watches').click()
  await page.waitForTimeout(1000)
  await expect(page).toHaveURL(/category=Watches/)
})

// BUG-99: only the sort changed is no filter, so no live lots says so.
test('with no live auctions and only the sort changed, the page says there are none', async ({ page }) => {
  sql("UPDATE auctions SET status = 'scheduled', starts_at = now() + interval '1 day' WHERE status = 'live'")
  await page.goto('/?sort=newest')
  await expect(main(page)).toContainText('No live auctions right now.')
  await expect(main(page)).not.toContainText(noMatch)
})

// BUG-108: a search longer than the API takes is cut to 200 characters, not a load error.
test('a search of 201 characters still loads the catalog', async ({ page }) => {
  const long = 'a'.repeat(201)
  await page.goto(`/?q=${long}`)
  await expect(main(page)).not.toContainText("We couldn't load auctions.")
  await expect(main(page)).toContainText(noMatch)
  await expect(searchBox(page)).toHaveValue('a'.repeat(200))
})
