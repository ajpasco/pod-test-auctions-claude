import { execFileSync } from 'node:child_process'
import { createServer, request as send, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { FrontEnd, port } from './support/front-end.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData } from './support/session.ts'

const porsche = '1989 Porsche 911 Turbo'
const rolex = '1971 Rolex Submariner 1680'
const eames = 'Eames lounge chair and ottoman'

const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })
const bannerTitle = (page: Page) => banner(page).getByRole('heading')
const previous = (page: Page) => banner(page).getByRole('button', { name: 'Previous featured auction' })
const next = (page: Page) => banner(page).getByRole('button', { name: 'Next featured auction' })
const cards = (page: Page) => page.getByRole('main').getByRole('article')
const header = (page: Page) => page.getByRole('banner')
const searchBox = (page: Page) => header(page).getByRole('searchbox')
const chip = (page: Page, name: string) =>
  page.getByRole('group', { name: 'Category' }).getByRole('button', { name, exact: true })
const clearFilters = (page: Page) => page.getByRole('main').getByRole('link', { name: 'Clear filters' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], { cwd: '../api' })
}

const lot = (number: number) => `listing_id = (SELECT id FROM listings WHERE lot_number = ${number})`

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

/** Passes every call on to the API, except the banner's, which gets no answer. */
async function withoutFeatured(run: (url: string) => Promise<void>) {
  const gate: Server = createServer((request, response) => {
    const path = request.url ?? ''
    if (path.startsWith('/api/featured')) return void request.socket.destroy()
    const { method, headers } = request
    const onward = send({ port: process.env.API_PORT, path, method, headers }, (answer) => {
      response.writeHead(answer.statusCode!, answer.headers)
      answer.pipe(response)
    })
    onward.on('error', () => response.destroy())
    request.pipe(onward)
  })
  await new Promise<void>((resolve) => gate.listen(0, '127.0.0.1', resolve))
  const apiUrl = `http://127.0.0.1:${(gate.address() as AddressInfo).port}`
  const frontEnd = new FrontEnd(port(6), { API_INTERNAL_URL: apiUrl })
  try {
    await frontEnd.ready()
    await run(frontEnd.url)
  } finally {
    await frontEnd.stop()
    gate.closeAllConnections()
    gate.close()
  }
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('the banner shows the three live lots with the most bids, one at a time', async ({ page }) => {
  await page.goto('/')
  await expect(banner(page)).toBeVisible()
  // Above the catalog's heading.
  const bannerBox = (await banner(page).boundingBox())!
  const headingBox = (await page.getByRole('heading', { level: 1 }).boundingBox())!
  expect(bannerBox.y + bannerBox.height).toBeLessThanOrEqual(headingBox.y)

  // 47 bids, then 31, then 26.
  await expect(bannerTitle(page)).toHaveText(porsche)
  await expect(banner(page)).toContainText('Current bid')
  await expect(banner(page)).toContainText('$128,500')
  await expect(banner(page)).toContainText('Ends in')
  await expect(banner(page).locator('time')).toHaveText(/^03h 1\dm \d\ds$|^03h 20m 00s$/)
  await expect(banner(page).getByRole('img', { name: porsche })).toBeVisible()
  await expect
    .poll(() => banner(page).getByRole('img').evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBeGreaterThan(0)
  await expect(banner(page).getByRole('link', { name: 'View auction' })).toHaveAttribute('href', '/lots/1308')
  await checkScreens(page)

  await next(page).click()
  await expect(bannerTitle(page)).toHaveText(rolex)
  await expect(banner(page)).toContainText('$14,200')
  await expect(banner(page).getByRole('link', { name: 'View auction' })).toHaveAttribute('href', '/lots/1304')
  await next(page).click()
  await expect(bannerTitle(page)).toHaveText(eames)
  await expect(banner(page)).toContainText('$4,650')
  // Round again from the last.
  await next(page).click()
  await expect(bannerTitle(page)).toHaveText(porsche)
  await previous(page).click()
  await expect(bannerTitle(page)).toHaveText(eames)
  await previous(page).click()
  await expect(bannerTitle(page)).toHaveText(rolex)
  await previous(page).click()
  await expect(bannerTitle(page)).toHaveText(porsche)
  // The catalog below is as it was.
  await expect(cards(page)).toHaveCount(12)

  await banner(page).getByRole('link', { name: 'View auction' }).click()
  await expect(page.getByRole('dialog').getByRole('heading', { name: porsche })).toBeVisible()
})

test('the banner goes while searching, filtering or looking at closed lots', async ({ page }) => {
  await page.goto('/')
  await expect(banner(page)).toBeVisible()

  await searchBox(page).fill('hasselblad')
  await searchBox(page).press('Enter')
  await expect(page).toHaveURL(/q=hasselblad/)
  await expect(cards(page)).toHaveCount(1)
  await expect(banner(page)).toHaveCount(0)
  await clearFilters(page).click()
  await expect(page).toHaveURL(/\/$/)
  await expect(banner(page)).toBeVisible()

  await chip(page, 'Cameras').click()
  await expect(page).toHaveURL(/category=Cameras/)
  await expect(banner(page)).toHaveCount(0)
  await clearFilters(page).click()
  await expect(banner(page)).toBeVisible()

  await page.goto('/?highest=2600')
  await expect(banner(page)).toHaveCount(0)

  await page.goto('/?show=closed')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Closed auctions')
  await expect(banner(page)).toHaveCount(0)
  await page.goto('/')
  await expect(banner(page)).toBeVisible()
  await expect(bannerTitle(page)).toHaveText(porsche)
})

test('two live lots show two, one shows no buttons, and none shows no banner', async ({ page }) => {
  sql(
    "UPDATE auctions SET status = 'cancelled' WHERE listing_id IN " +
      '(SELECT id FROM listings WHERE lot_number NOT IN (1308, 1304))',
  )
  await page.goto('/')
  await expect(bannerTitle(page)).toHaveText(porsche)
  await next(page).click()
  await expect(bannerTitle(page)).toHaveText(rolex)
  await next(page).click()
  await expect(bannerTitle(page)).toHaveText(porsche)
  await previous(page).click()
  await expect(bannerTitle(page)).toHaveText(rolex)

  sql(`UPDATE auctions SET status = 'cancelled' WHERE ${lot(1304)}`)
  await page.reload()
  await expect(bannerTitle(page)).toHaveText(porsche)
  await expect(banner(page).getByRole('button', { name: /featured auction/ })).toHaveCount(0)
  await checkScreens(page)

  sql(`UPDATE auctions SET status = 'cancelled' WHERE ${lot(1308)}`)
  await page.reload()
  await expect(page.getByRole('main')).toContainText('No live auctions right now.')
  await expect(banner(page)).toHaveCount(0)
})

test('lots with equal bids come in the same order on every load', async ({ page }) => {
  sql(`UPDATE auctions SET bid_count = 47 WHERE ${lot(1291)} OR ${lot(1304)}`)
  await page.goto('/')
  const order = async () => {
    const titles: string[] = []
    for (let shown = 0; shown < 3; shown++) {
      titles.push((await bannerTitle(page).textContent())!)
      await next(page).click()
    }
    return titles
  }
  const first = await order()
  expect(new Set(first)).toEqual(new Set([porsche, rolex, eames]))
  for (let load = 0; load < 3; load++) {
    await page.reload()
    await expect(bannerTitle(page)).toHaveText(first[0])
    expect(await order()).toEqual(first)
  }
})

test("when the banner's call fails, the catalog still shows, with no banner", async ({ page }) => {
  await withoutFeatured(async (url) => {
    await page.goto(url)
    await expect(cards(page)).toHaveCount(12)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Live auctions')
    await expect(banner(page)).toHaveCount(0)
    await expect(page.getByRole('main')).not.toContainText("We couldn't load auctions")
  })
})

test('12 minutes left shows the lighter red on the dark banner', async ({ page }) => {
  // The Rolex, which ends after 12 minutes, leads the banner.
  sql(`UPDATE auctions SET bid_count = 99 WHERE ${lot(1304)}`)
  await page.goto('/')
  await expect(bannerTitle(page)).toHaveText(rolex)
  const time = banner(page).locator('time')
  await expect(time).toHaveText(/^1[12]m \d\ds$/)
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    // Not the red the light page's cards use, which is too dark on the banner.
    const onCard = await cards(page).first().locator('time').evaluate((each) => getComputedStyle(each).color)
    const onBanner = await time.evaluate((each) => getComputedStyle(each).color)
    if (colorScheme === 'light') expect(onBanner).not.toBe(onCard)
    // The screen check measures every text against what is behind it: 4.5:1 or more.
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
})

test('the text sits over the photo at 1280, and under it at 390, with no sideways scroll', async ({ page }) => {
  await page.goto('/')
  const photo = banner(page).getByRole('img', { name: porsche })
  const title = bannerTitle(page)

  await page.setViewportSize({ width: 1280, height: 800 })
  let photoBox = (await photo.boundingBox())!
  let titleBox = (await title.boundingBox())!
  const bannerBox = (await banner(page).boundingBox())!
  // The photo fills the right side, the full height, and the text is on the left of the same band.
  expect(photoBox.height).toBeCloseTo(bannerBox.height, 0)
  expect(photoBox.x + photoBox.width).toBeCloseTo(bannerBox.x + bannerBox.width, 0)
  expect(titleBox.x).toBeLessThan(photoBox.x)
  expect(titleBox.y).toBeGreaterThan(photoBox.y)
  expect(titleBox.y + titleBox.height).toBeLessThan(photoBox.y + photoBox.height)
  await checkScreen(page)

  for (const width of [670, 390]) {
    await page.setViewportSize({ width, height: 800 })
    photoBox = (await photo.boundingBox())!
    titleBox = (await title.boundingBox())!
    expect(titleBox.y, `at ${width}`).toBeGreaterThanOrEqual(photoBox.y + photoBox.height)
    expect(photoBox.width / photoBox.height, `at ${width}`).toBeCloseTo(4 / 3, 1)
    await expect(previous(page), `at ${width}`).toBeVisible()
    await expect(next(page), `at ${width}`).toBeVisible()
    await checkScreen(page)
  }

  // Above 670, the text is over the photo again.
  await page.setViewportSize({ width: 671, height: 800 })
  photoBox = (await photo.boundingBox())!
  titleBox = (await title.boundingBox())!
  expect(titleBox.y).toBeLessThan(photoBox.y + photoBox.height)
  await page.setViewportSize({ width: 1280, height: 800 })
})
