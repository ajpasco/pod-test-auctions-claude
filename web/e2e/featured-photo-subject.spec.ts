import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// STR-85, BUG-391: from 671 pixels up, the featured photo fills the whole banner, its left side
// darkens under the copy, and the whole subject stays clear on the right (REQ-27 AC1), as v-browse
// and b-browse draw the whole car. The banner stays about 350 pixels tall at 1,200 (REQ-27 AC6),
// and at 670 and below keeps the whole 4:3 photo above the copy (REQ-27 AC7).

// The three featured lots, most bids first.
const featured = ['1989 Porsche 911 Turbo', '1971 Rolex Submariner 1680', 'Eames lounge chair and ottoman']

const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })
const next = (page: Page) => banner(page).getByRole('button', { name: 'Next featured auction' })
const cards = (page: Page) => page.getByRole('main').getByRole('article')

/** Where each of the banner's images paints its picture, from its box, object-fit and object-position. */
const paintings = (where: Locator) =>
  where.evaluate((section) =>
    [...section.querySelectorAll('img')].map((element) => {
      const box = element.getBoundingClientRect()
      const style = getComputedStyle(element)
      const [naturalWidth, naturalHeight] = [element.naturalWidth, element.naturalHeight]
      const [across, down] = [box.width / naturalWidth, box.height / naturalHeight]
      let [width, height] = [box.width, box.height]
      if (style.objectFit !== 'fill') {
        const scale =
          style.objectFit === 'cover'
            ? Math.max(across, down)
            : style.objectFit === 'contain'
              ? Math.min(across, down)
              : style.objectFit === 'scale-down'
                ? Math.min(1, across, down)
                : 1
        ;[width, height] = [naturalWidth * scale, naturalHeight * scale]
      }
      const [x, y] = style.objectPosition.split(' ')
      const place = (value: string, room: number) =>
        value.endsWith('%') ? (room * parseFloat(value)) / 100 : parseFloat(value)
      const left = box.left + place(x, box.width - width)
      const top = box.top + place(y, box.height - height)
      return {
        alt: element.alt,
        loaded: element.complete && naturalWidth > 0,
        box: { left: box.left, top: box.top, right: box.right, bottom: box.bottom },
        picture: { left, top, right: left + width, bottom: top + height },
      }
    }),
  )

/** The banner's box and the right edge of its copy: the title, figures and buttons. */
const frame = (page: Page) =>
  banner(page).evaluate((section) => {
    const box = section.getBoundingClientRect()
    const copy = [...section.querySelectorAll('h2, dl, a, button[aria-label^="Watch"], p')]
      .filter((element) => element.checkVisibility() && element.getBoundingClientRect().width > 1)
      .map((element) => element.getBoundingClientRect().right)
    return {
      banner: { left: box.left, top: box.top, right: box.right, bottom: box.bottom },
      copyRight: Math.max(...copy),
    }
  })

/** Waits until every image in the banner has loaded, so each one's own shape is known. */
async function loaded(page: Page) {
  await expect.poll(async () => (await paintings(banner(page))).every((image) => image.loaded)).toBe(true)
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('at 1280, each featured photo fills the banner and shows its whole subject on the right, clear of the copy', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.goto('/')
  for (const title of featured) {
    await expect(banner(page).getByRole('heading')).toHaveText(title)
    await expect(banner(page).getByRole('img', { name: title })).toBeVisible()
    await loaded(page)
    const images = await paintings(banner(page))
    const { banner: box, copyRight } = await frame(page)

    // The lot's photo, as named: its box fills the banner, and the whole picture shows inside it,
    // at the right, clear of the copy.
    const photo = images.find((image) => image.alt === title)!
    for (const side of ['left', 'top', 'right', 'bottom'] as const) {
      expect(photo.box[side], `${title}: the photo's box, ${side}`).toBeCloseTo(box[side], 0)
    }
    expect(photo.picture.left, `${title}: whole, left`).toBeGreaterThanOrEqual(box.left - 0.5)
    expect(photo.picture.top, `${title}: whole, top`).toBeGreaterThanOrEqual(box.top - 0.5)
    expect(photo.picture.bottom, `${title}: whole, bottom`).toBeLessThanOrEqual(box.bottom + 0.5)
    expect(photo.picture.right, `${title}: on the right`).toBeCloseTo(box.right, 0)
    expect(photo.picture.left, `${title}: clear of the copy`).toBeGreaterThan(copyRight)

    // The photo fills the whole banner: some picture of it is painted over every part.
    const filled = images.some(
      (image) =>
        image.picture.left <= box.left + 0.5 &&
        image.picture.top <= box.top + 0.5 &&
        image.picture.right >= box.right - 0.5 &&
        image.picture.bottom >= box.bottom - 0.5 &&
        image.box.left <= box.left + 0.5 &&
        image.box.right >= box.right - 0.5,
    )
    expect(filled, `${title}: the banner is filled`).toBe(true)
    // Only the lot's photo has a name; any other picture of it is decoration.
    await expect(banner(page).getByRole('img')).toHaveCount(1)

    // The left side darkens under the copy.
    const shade = await banner(page).evaluate((section) => getComputedStyle(section, '::before').backgroundImage)
    expect(shade).toMatch(/^linear-gradient\(90deg/)

    await next(page).click()
  }
})

test('at 1,200 the banner is about 350 pixels tall and the first row of cards shows in a 750 pixel window', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1200, height: 750 })
  await page.goto('/')
  await expect(banner(page).getByRole('heading')).toHaveText(featured[0])
  await loaded(page)
  const { banner: box } = await frame(page)
  expect(box.bottom - box.top).toBeGreaterThanOrEqual(340)
  expect(box.bottom - box.top).toBeLessThanOrEqual(360)
  await expect(cards(page).first()).toBeInViewport()
})

for (const width of [670, 390]) {
  test(`at ${width} the whole 4:3 photo sits above the copy`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 })
    await page.goto('/')
    await expect(banner(page).getByRole('heading')).toHaveText(featured[0])
    await loaded(page)
    const photo = (await paintings(banner(page))).find((image) => image.alt === featured[0])!
    const { banner: box } = await frame(page)
    const [boxWidth, boxHeight] = [photo.box.right - photo.box.left, photo.box.bottom - photo.box.top]
    expect(boxWidth / boxHeight).toBeCloseTo(4 / 3, 1)
    expect(boxWidth).toBeCloseTo(box.right - box.left, 0)
    // Within a pixel: the box's height is rounded, so a picture that covers it may pass it by less.
    for (const side of ['left', 'top', 'right', 'bottom'] as const) {
      expect(Math.abs(photo.picture[side] - photo.box[side]), side).toBeLessThanOrEqual(1)
    }
    const title = (await banner(page).getByRole('heading').boundingBox())!
    expect(title.y).toBeGreaterThanOrEqual(photo.box.bottom)
    // Nothing else is drawn over the banner's top beside the photo.
    for (const image of await paintings(banner(page))) {
      if (image.alt === featured[0]) continue
      expect(image.box.right - image.box.left, 'decoration hidden').toBe(0)
    }
  })
}
