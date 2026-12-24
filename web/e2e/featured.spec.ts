import { execFileSync } from 'node:child_process'
import { createServer, request as send, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { FrontEnd, port } from './support/front-end.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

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
    // BUG-115: the lighter red itself, --red-on-night, in both settings.
    expect(onBanner).toBe('rgb(255, 138, 115)')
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
  // The photo fills the whole banner, and the text is on its left side (REQ-27 AC1).
  expect(photoBox.height).toBeCloseTo(bannerBox.height, 0)
  expect(photoBox.x + photoBox.width).toBeCloseTo(bannerBox.x + bannerBox.width, 0)
  expect(photoBox.x).toBeCloseTo(bannerBox.x, 0)
  expect(titleBox.x + titleBox.width).toBeLessThan(photoBox.x + photoBox.width / 2 + 1)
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

// STR-66: the banner as the founder drew it (REQ-27).

const dots = (page: Page) => banner(page).getByTestId('featured-dots').locator('span')
const label = (page: Page) => banner(page).getByText('Featured auction', { exact: true })
const watchHeart = (page: Page) => banner(page).getByRole('button', { name: /^(Watch|Stop watching) / })
type Box = { x: number; y: number; width: number; height: number }
const overlap = (a: Box, b: Box) =>
  a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height
const style = (locator: ReturnType<Page['locator']>, property: string, pseudo?: string) =>
  locator.evaluate(
    (element, [name, after]) => getComputedStyle(element, after ?? null).getPropertyValue(name!),
    [property, pseudo] as const,
  )
/** The widths of the dots, in order. */
const dotWidths = (page: Page) => dots(page).evaluateAll((all) => all.map((dot) => dot.getBoundingClientRect().width))

test('at 1,200 by 750 the photo fills the banner, about 350 pixels tall, and the first cards show', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1200, height: 750 })
  await page.goto('/')
  const bannerBox = (await banner(page).boundingBox())!
  const photoBox = (await banner(page).getByRole('img', { name: porsche }).boundingBox())!
  for (const side of ['x', 'y', 'width', 'height'] as const) expect(photoBox[side], side).toBeCloseTo(bannerBox[side], 0)
  expect(bannerBox.height).toBeGreaterThanOrEqual(340)
  expect(bannerBox.height).toBeLessThanOrEqual(362)
  // Darkened on the left, clear on the right.
  const shade = await style(banner(page), 'background-image', '::before')
  expect(shade).toMatch(/^linear-gradient\(90deg, rgba\(0, 0, 0, 0\.\d+\) 0%.*rgba\(0, 0, 0, 0\) \d+%\)$/)
  // The top of the first row of cards is in the window.
  const firstCard = (await cards(page).first().boundingBox())!
  expect(firstCard.y).toBeLessThan(750)
})

test('the label, the figures and the dots', async ({ page }) => {
  await page.setViewportSize({ width: 1200, height: 750 })
  await page.goto('/')
  await expect(label(page)).toBeVisible()
  expect(await style(label(page), 'text-transform')).toBe('uppercase')
  expect(await style(label(page), 'font-size')).toBe('12px')
  // The red dot before it.
  expect(await style(label(page), 'background-color', '::before')).toBe('rgb(244, 66, 35)')
  expect(await style(label(page), 'border-radius', '::before')).toBe('50%')
  const labelBox = (await label(page).boundingBox())!
  expect(labelBox.y + labelBox.height).toBeLessThanOrEqual((await bannerTitle(page).boundingBox())!.y)

  const figures = banner(page).locator('dd')
  await expect(figures).toHaveCount(2)
  for (const at of [0, 1]) expect(await style(figures.nth(at), 'font-size')).toBe('22px')
  const second = banner(page).locator('dl > div').nth(1)
  expect(await style(second, 'border-left-width')).toBe('1px')
  expect(await style(second, 'border-left-style')).toBe('solid')

  await expect(dots(page)).toHaveCount(3)
  const widths = await dotWidths(page)
  expect(widths[0]).toBeCloseTo(22, 0)
  expect(widths[1]).toBeCloseTo(6, 0)
  expect(widths[2]).toBeCloseTo(6, 0)
  // Centred, near the bottom.
  const bannerBox = (await banner(page).boundingBox())!
  const dotsBox = (await banner(page).getByTestId('featured-dots').boundingBox())!
  expect(dotsBox.x + dotsBox.width / 2).toBeCloseTo(bannerBox.x + bannerBox.width / 2, 0)
  expect(bannerBox.y + bannerBox.height - (dotsBox.y + dotsBox.height)).toBeLessThan(60)
  await checkScreens(page)
})

test('a screen reader hears "1 of 3", and the dots themselves are hidden from it', async ({ page }) => {
  await page.goto('/')
  await expect(banner(page).getByTestId('featured-dots')).toHaveAttribute('aria-hidden', 'true')
  expect(await banner(page).ariaSnapshot()).toContain('1 of 3')
  await next(page).click()
  expect(await banner(page).ariaSnapshot()).toContain('2 of 3')
})

test('next and previous move the longer dot with the auction', async ({ page }) => {
  await page.goto('/')
  const longest = async () => {
    const widths = await dotWidths(page)
    return widths.indexOf(Math.max(...widths))
  }
  // The banner streams in after the page.
  await expect(dots(page)).toHaveCount(3)
  expect(await longest()).toBe(0)
  await next(page).click()
  await expect(bannerTitle(page)).toHaveText(rolex)
  expect(await longest()).toBe(1)
  await next(page).click()
  expect(await longest()).toBe(2)
  await next(page).click()
  expect(await longest()).toBe(0)
  await previous(page).click()
  await expect(bannerTitle(page)).toHaveText(eames)
  expect(await longest()).toBe(2)
})

test('the heart and the arrows are drawn on the photo', async ({ page }) => {
  await page.goto('/')
  const heart = watchHeart(page)
  // 1.5 pixels, which the browser draws as whole device pixels.
  expect(parseFloat(await style(heart, 'border-top-width'))).toBeGreaterThanOrEqual(1)
  expect(await style(heart, 'border-top-color')).toBe('rgba(255, 255, 255, 0.75)')
  expect(await style(heart, 'border-top-style')).toBe('solid')
  expect(await style(heart, 'background-color')).toBe('rgba(0, 0, 0, 0.25)')
  expect(await style(heart, 'color')).toBe('rgb(255, 255, 255)')
  expect(await style(heart, 'border-radius')).toBe('999px')
  for (const arrow of [previous(page), next(page)]) {
    expect(await style(arrow, 'background-color')).toBe('rgba(0, 0, 0, 0.35)')
    expect(await style(arrow, 'color')).toBe('rgb(255, 255, 255)')
    expect(await style(arrow, 'box-shadow')).toMatch(/inset/)
  }
  // At the lower right.
  const bannerBox = (await banner(page).boundingBox())!
  const nextBox = (await next(page).boundingBox())!
  expect(bannerBox.x + bannerBox.width - (nextBox.x + nextBox.width)).toBeCloseTo(20, 0)
  expect(bannerBox.y + bannerBox.height - (nextBox.y + nextBox.height)).toBeCloseTo(20, 0)
})

test.describe('signed in', () => {
  test.beforeEach(async ({ context, baseURL }) => {
    await signIn(context, baseURL!, 'priya@example.com')
  })

  test('watching from the banner fills its circle red, and the card and the lot agree', async ({ page }) => {
    await page.goto('/')
    await page.waitForLoadState('networkidle')
    await banner(page).getByRole('button', { name: `Watch ${porsche}`, exact: true }).click()
    const watched = banner(page).getByRole('button', { name: `Stop watching ${porsche}`, exact: true })
    await expect(watched).toHaveAttribute('aria-pressed', 'true')
    expect(await style(watched.locator('svg'), 'fill')).toBe('rgb(255, 138, 115)')
    expect(await style(watched, 'color')).toBe('rgb(255, 138, 115)')
    const card = cards(page).filter({ has: page.getByRole('heading', { name: porsche }) })
    await expect(card.getByRole('button', { name: `Stop watching ${porsche}`, exact: true })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    await banner(page).getByRole('link', { name: 'View auction' }).click()
    const lot = page.getByRole('dialog', { name: porsche })
    await expect(lot.getByRole('button', { name: `Stop watching ${porsche}`, exact: true })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
  })

  test("with an 80-character title, the heart's failure message shows whole", async ({ page }) => {
    const long = '1989 Porsche 911 Turbo coupe in Guards Red with its books, keys, and a tool roll'
    expect(long).toHaveLength(80)
    sql(`UPDATE listings SET title = '${long}' WHERE lot_number = 1308`)
    for (const width of [1200, 671, 390]) {
      await page.setViewportSize({ width, height: 750 })
      await page.goto('/')
      await page.waitForLoadState('networkidle')
      await page.route(/\/api\/auctions\/\d+\/watch$/, (route) => route.abort())
      await banner(page).getByRole('button', { name: `Watch ${long}`, exact: true }).click()
      const message = banner(page).getByRole('alert')
      await expect(message).toContainText("That didn't go through. Try again.")
      const box = (await message.boundingBox())!
      const bannerBox = (await banner(page).boundingBox())!
      expect(box.x, `at ${width}`).toBeGreaterThanOrEqual(bannerBox.x)
      expect(box.y + box.height, `at ${width}`).toBeLessThanOrEqual(bannerBox.y + bannerBox.height)
      expect(box.x + box.width, `at ${width}`).toBeLessThanOrEqual(bannerBox.x + bannerBox.width)
      for (const covered of [previous(page), next(page), banner(page).getByTestId('featured-dots')]) {
        expect(overlap(box, (await covered.boundingBox())!), `at ${width}`).toBe(false)
      }
      await page.unrouteAll()
    }
  })
})

test('an 80-character title wraps and the banner grows; nothing is cut off', async ({ page }) => {
  const long = '1989 Porsche 911 Turbo coupe in Guards Red with its books, keys, and a tool roll'
  expect(long).toHaveLength(80)
  sql(`UPDATE listings SET title = '${long}' WHERE lot_number = 1308`)
  for (const width of [1200, 961, 671, 390]) {
    await page.setViewportSize({ width, height: 750 })
    await page.goto('/')
    await expect(bannerTitle(page)).toHaveText(long)
    const bannerBox = (await banner(page).boundingBox())!
    if (width === 1200) expect(bannerBox.height).toBeGreaterThan(362)
    const parts = [label(page), bannerTitle(page), banner(page).locator('dl'), banner(page).getByRole('link', { name: 'View auction' }), watchHeart(page)]
    for (const part of parts) {
      const box = (await part.boundingBox())!
      expect(box.y, `at ${width}`).toBeGreaterThanOrEqual(bannerBox.y)
      expect(box.y + box.height, `at ${width}`).toBeLessThanOrEqual(bannerBox.y + bannerBox.height)
      expect(box.x + box.width, `at ${width}`).toBeLessThanOrEqual(bannerBox.x + bannerBox.width)
      for (const control of [previous(page), next(page), banner(page).getByTestId('featured-dots')]) {
        expect(overlap(box, (await control.boundingBox())!), `at ${width}`).toBe(false)
      }
    }
    // No word runs out of the title sideways.
    expect(
      await bannerTitle(page).evaluate((title) => title.scrollWidth <= title.clientWidth + 1),
      `at ${width}`,
    ).toBe(true)
    await checkScreen(page)
  }
})

test('two featured auctions show two dots; one shows no dots and no buttons', async ({ page }) => {
  sql(
    "UPDATE auctions SET status = 'cancelled' WHERE listing_id IN " +
      '(SELECT id FROM listings WHERE lot_number NOT IN (1308, 1304))',
  )
  await page.goto('/')
  await expect(dots(page)).toHaveCount(2)
  expect(await banner(page).ariaSnapshot()).toContain('1 of 2')

  sql(`UPDATE auctions SET status = 'cancelled' WHERE ${lot(1304)}`)
  await page.reload()
  await expect(bannerTitle(page)).toHaveText(porsche)
  await expect(banner(page).getByTestId('featured-dots')).toHaveCount(0)
  await expect(banner(page).getByRole('button', { name: /featured auction/ })).toHaveCount(0)
  expect(await banner(page).ariaSnapshot()).not.toContain('1 of 1')
  await expect(label(page)).toBeVisible()
})

test('at 670 and below the photo is above the copy on dark, with the label and centred dots', async ({ page }) => {
  await page.goto('/')
  for (const width of [670, 390]) {
    await page.setViewportSize({ width, height: 800 })
    const bannerBox = (await banner(page).boundingBox())!
    const photoBox = (await banner(page).getByRole('img', { name: porsche }).boundingBox())!
    const labelBox = (await label(page).boundingBox())!
    expect(labelBox.y, `at ${width}`).toBeGreaterThanOrEqual(photoBox.y + photoBox.height)
    expect(labelBox.y + labelBox.height, `at ${width}`).toBeLessThanOrEqual((await bannerTitle(page).boundingBox())!.y)
    expect(await style(banner(page), 'display', '::before'), `at ${width}`).toBe('none')
    await expect(dots(page)).toHaveCount(3)
    const dotsBox = (await banner(page).getByTestId('featured-dots').boundingBox())!
    expect(dotsBox.x + dotsBox.width / 2, `at ${width}`).toBeCloseTo(bannerBox.x + bannerBox.width / 2, 0)
    expect(dotsBox.y, `at ${width}`).toBeGreaterThan(photoBox.y + photoBox.height)
    for (const arrow of [previous(page), next(page), banner(page).getByRole('link', { name: 'View auction' })]) {
      expect(overlap(dotsBox, (await arrow.boundingBox())!), `at ${width}`).toBe(false)
    }
    await checkScreen(page)
  }
})

test('in the dark setting the text meets 4.5:1, and View auction keeps dark text', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await page.goto('/')
  expect(await style(banner(page).getByRole('link', { name: 'View auction' }), 'color')).toBe('rgb(23, 23, 25)')
  expect(await style(label(page), 'color')).toBe('rgb(255, 255, 255)')
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await checkScreen(page)
  }
  await expect(dots(page)).toHaveCount(3)
})

test("the browser takes the photo's 1,600-pixel copy at 1,200 pixels", async ({ page }) => {
  await page.setViewportSize({ width: 1200, height: 750 })
  await page.goto('/')
  const photo = banner(page).getByRole('img', { name: porsche })
  await expect.poll(() => photo.evaluate((image: HTMLImageElement) => image.currentSrc)).not.toBe('')
  const [taken, large] = await photo.evaluate((image: HTMLImageElement) => [
    image.currentSrc,
    new URL(image.srcset.split(',').map((one) => one.trim().split(' ')).find(([, width]) => width === '1600w')![0], location.href).href,
  ])
  expect(taken).toBe(large)
})

test("BUG-113: the title drops to 32 pixels at 960 and below", async ({ page }) => {
  await page.goto('/')
  for (const [width, size] of [[1280, '58px'], [961, '58px'], [960, '32px'], [671, '32px'], [390, '32px']] as const) {
    await page.setViewportSize({ width, height: 800 })
    expect(await style(bannerTitle(page), 'font-size'), `at ${width}`).toBe(size)
  }
})

test('BUG-114: the browse page stays when the featured list gets shorter after a sort', async ({ page }) => {
  sql(
    "UPDATE auctions SET status = 'cancelled' WHERE listing_id IN " +
      '(SELECT id FROM listings WHERE lot_number NOT IN (1308, 1304, 1291))',
  )
  await page.goto('/')
  await next(page).click()
  await next(page).click()
  await expect(bannerTitle(page)).toHaveText(eames)
  sql(`UPDATE auctions SET status = 'scheduled' WHERE ${lot(1308)} OR ${lot(1304)}`)
  await page.getByLabel('Sort by').selectOption({ label: 'Most bids' })
  await expect(page).toHaveURL(/sort=/)
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Live auctions')
  await expect(page.getByRole('main')).not.toContainText("We couldn't load auctions")
  await expect(bannerTitle(page)).toHaveText(eames)
})
