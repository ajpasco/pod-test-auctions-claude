import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-85, BUG-146: the lot's photo and Zoom keep each photo's own shape, so the whole of a portrait
// or wide photo can be seen, and dragging or the arrow keys reach every part of it (REQ-14 AC4).
// The sample photos are 4:3, so the Leica's (lot 1268) is answered here with a drawing of another
// shape: the photo's file is test data, served in place of the sample one.

const leica = 'Leica M6 Classic'
const porsche = '1989 Porsche 911 Turbo'

/** A drawing `width` by `height`, with a band at its top and bottom, as a lot photo. */
const drawing = (width: number, height: number) =>
  `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}">` +
  `<rect width="${width}" height="${height}" fill="#cfd8dc"/>` +
  `<rect width="${width}" height="${height / 10}" fill="#d32f2f"/>` +
  `<rect y="${height * 0.9}" width="${width}" height="${height / 10}" fill="#1976d2"/></svg>`

/** Answers the Leica's photo, in every size, with a drawing of this shape. */
async function leicaPhotoIs(page: Page, width: number, height: number) {
  await page.route('**/sample-1268-1-*/**', (route) =>
    route.fulfill({ contentType: 'image/svg+xml', body: drawing(width, height) }),
  )
}

const lot = (page: Page, title: string) => page.getByRole('dialog', { name: title })
const zoomed = (page: Page) => page.getByRole('dialog', { name: /zoomed$/ })
const view = (page: Page) => zoomed(page).getByRole('region', { name: 'Enlarged photo' })

async function open(page: Page, number: number) {
  await page.goto(`/lots/${number}`)
}

/** Waits until the photo has loaded and the page has marked its shape, so the shape is known. */
async function loaded(image: Locator) {
  await expect.poll(() => image.evaluate((element: HTMLImageElement) => element.naturalWidth)).toBeGreaterThan(0)
  await expect(image).toHaveAttribute('data-shape', /^(other|four-by-three)$/)
}

/**
 * Where the picture itself is painted, worked out from the image's box, its object-fit and
 * object-position and the file's own size, beside the box.
 */
const painted = (image: Locator) =>
  image.evaluate((element: HTMLImageElement) => {
    const box = element.getBoundingClientRect()
    const style = getComputedStyle(element)
    const [naturalWidth, naturalHeight] = [element.naturalWidth, element.naturalHeight]
    let scale = 1
    const [across, down] = [box.width / naturalWidth, box.height / naturalHeight]
    if (style.objectFit === 'cover') scale = Math.max(across, down)
    else if (style.objectFit === 'contain') scale = Math.min(across, down)
    else if (style.objectFit === 'scale-down') scale = Math.min(1, across, down)
    const [width, height] =
      style.objectFit === 'fill' ? [box.width, box.height] : [naturalWidth * scale, naturalHeight * scale]
    const [x, y] = style.objectPosition.split(' ')
    const place = (value: string, room: number) =>
      value.endsWith('%') ? (room * parseFloat(value)) / 100 : parseFloat(value)
    const left = box.left + place(x, box.width - width)
    const top = box.top + place(y, box.height - height)
    return {
      box: { left: box.left, top: box.top, right: box.right, bottom: box.bottom },
      picture: { left, top, right: left + width, bottom: top + height },
    }
  })

/** The share of the picture's width and height that lies inside its box, so can be seen, to 1%. */
async function shownShare(image: Locator) {
  const { box, picture } = await painted(image)
  const width = picture.right - picture.left
  const height = picture.bottom - picture.top
  const share = (inside: number, whole: number) => Math.round((inside / whole) * 100) / 100
  return {
    width: share(Math.min(box.right, picture.right) - Math.max(box.left, picture.left), width),
    height: share(Math.min(box.bottom, picture.bottom) - Math.max(box.top, picture.top), height),
  }
}

const scroll = (page: Page) =>
  view(page).evaluate((element) => ({
    left: element.scrollLeft,
    top: element.scrollTop,
    right: element.scrollWidth - element.clientWidth,
    bottom: element.scrollHeight - element.clientHeight,
  }))

/** Presses a key until the view stops moving. */
async function pressToEdge(page: Page, key: string) {
  for (let press = 0; press < 80; press++) {
    const before = await scroll(page)
    await page.keyboard.press(key)
    const after = await scroll(page)
    if (after.left === before.left && after.top === before.top) return
  }
  throw new Error(`${key} never reached an edge`)
}

/** The enlarged photo's box against its view's. */
async function edges(page: Page) {
  const image = (await view(page).getByRole('img').boundingBox())!
  const frame = (await view(page).boundingBox())!
  return {
    top: image.y - frame.y,
    bottom: frame.y + frame.height - (image.y + image.height),
    left: image.x - frame.x,
    right: frame.x + frame.width - (image.x + image.width),
  }
}

/** Drags the photo from the view's centre by this much. */
async function drag(page: Page, by: { x: number; y: number }) {
  const box = (await view(page).boundingBox())!
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2]
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.mouse.move(x + by.x, y + by.y, { steps: 5 })
  await page.mouse.up()
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a 3:4 portrait photo shows whole on the lot, and in Zoom dragging and the keys reach its top and bottom', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await leicaPhotoIs(page, 600, 800)
  await open(page, 1268)

  // On the lot: the whole photo, centred in its place.
  const photo = lot(page, leica).getByRole('img', { name: leica })
  await loaded(photo)
  expect(await shownShare(photo)).toEqual({ width: 1, height: 1 })
  const { box, picture } = await painted(photo)
  expect(picture.left - box.left).toBeCloseTo(box.right - picture.right, 0)
  expect(picture.top - box.top).toBeCloseTo(box.bottom - picture.bottom, 0)

  // In Zoom: its own shape, enlarged past its view, and centred once loaded.
  await lot(page, leica).getByRole('button', { name: 'Zoom photo' }).click()
  const large = view(page).getByRole('img', { name: leica })
  await loaded(large)
  const size = (await large.boundingBox())!
  expect(size.height / size.width).toBeCloseTo(4 / 3, 2)
  expect(await shownShare(large)).toEqual({ width: 1, height: 1 })
  await expect.poll(async () => {
    const { top, bottom } = await scroll(page)
    return bottom > 0 && Math.abs(top - bottom / 2) <= 1
  }).toBe(true)

  // The arrow keys reach the top and the bottom.
  await pressToEdge(page, 'ArrowUp')
  expect((await edges(page)).top).toBeCloseTo(0, 0)
  await pressToEdge(page, 'ArrowDown')
  expect((await edges(page)).bottom).toBeCloseTo(0, 0)

  // Dragging does too: down shows the top, up shows the bottom.
  const { bottom } = await scroll(page)
  await drag(page, { x: 0, y: 200 })
  expect((await scroll(page)).top).toBeCloseTo(bottom - 200, -1)
  while ((await scroll(page)).top > 0) await drag(page, { x: 0, y: 300 })
  expect((await edges(page)).top).toBeCloseTo(0, 0)
  while ((await scroll(page)).top < bottom) await drag(page, { x: 0, y: -300 })
  expect((await edges(page)).bottom).toBeCloseTo(0, 0)
})

test('a 16:9 wide photo in Zoom keeps its shape, and its whole width can be reached', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await leicaPhotoIs(page, 1600, 900)
  await open(page, 1268)
  const photo = lot(page, leica).getByRole('img', { name: leica })
  await loaded(photo)
  expect(await shownShare(photo)).toEqual({ width: 1, height: 1 })

  await lot(page, leica).getByRole('button', { name: 'Zoom photo' }).click()
  const large = view(page).getByRole('img', { name: leica })
  await loaded(large)
  const size = (await large.boundingBox())!
  expect(size.height / size.width).toBeCloseTo(9 / 16, 2)
  expect(await shownShare(large)).toEqual({ width: 1, height: 1 })

  await pressToEdge(page, 'ArrowLeft')
  expect((await edges(page)).left).toBeCloseTo(0, 0)
  await pressToEdge(page, 'ArrowRight')
  expect((await edges(page)).right).toBeCloseTo(0, 0)
  await pressToEdge(page, 'ArrowUp')
  expect((await edges(page)).top).toBeCloseTo(0, 0)
  await pressToEdge(page, 'ArrowDown')
  expect((await edges(page)).bottom).toBeLessThanOrEqual(0.5)
})

test('the 4:3 sample photos are unchanged: they fill their place on the lot, and Zoom doubles them', async ({
  page,
  context,
  baseURL,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await open(page, 1308)
  const photo = lot(page, porsche).getByRole('img', { name: `${porsche}, photo 1 of 4` })
  await loaded(photo)
  const { box, picture } = await painted(photo)
  for (const side of ['left', 'top', 'right', 'bottom'] as const) {
    expect(picture[side], side).toBeCloseTo(box[side], 0)
  }
  await lot(page, porsche).getByRole('button', { name: 'Zoom photo' }).click()
  const large = view(page).getByRole('img')
  await loaded(large)
  const size = (await large.boundingBox())!
  const frame = (await view(page).boundingBox())!
  expect(size.height / size.width).toBeCloseTo(3 / 4, 2)
  expect(size.width).toBeCloseTo(frame.width * 2, 0)

  // On a phone with the bid form, where the place is lower than 4:3, the photo still fills it.
  await page.goto('about:blank')
  await signIn(context, baseURL!, 'priya@example.com')
  await page.setViewportSize({ width: 390, height: 844 })
  await open(page, 1308)
  await expect(lot(page, porsche).getByRole('button', { name: 'Review bid' })).toBeVisible()
  const small = lot(page, porsche).getByRole('img', { name: `${porsche}, photo 1 of 4` })
  await loaded(small)
  const phone = await painted(small)
  expect(phone.box.bottom - phone.box.top).toBeLessThan(((phone.box.right - phone.box.left) * 3) / 4 - 1)
  expect(phone.picture.left).toBeLessThanOrEqual(phone.box.left + 0.5)
  expect(phone.picture.right).toBeGreaterThanOrEqual(phone.box.right - 0.5)
  expect(phone.picture.top).toBeLessThanOrEqual(phone.box.top + 0.5)
  expect(phone.picture.bottom).toBeGreaterThanOrEqual(phone.box.bottom - 0.5)
})
