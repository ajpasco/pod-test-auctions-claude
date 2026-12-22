import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData } from './support/session.ts'

// The Porsche has four photos in the sample data, the Leica one.
const porsche = '1989 Porsche 911 Turbo'
const leica = 'Leica M6 Classic'

const lot = (page: Page, title: string) => page.getByRole('dialog', { name: title })
const zoomed = (page: Page) => page.getByRole('dialog', { name: /zoomed$/ })
/** The part of the zoomed photo that moves. */
const view = (page: Page) => zoomed(page).getByRole('region', { name: 'Enlarged photo' })

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

async function open(page: Page, number: number) {
  await page.goto(`/lots/${number}`)
  await page.waitForLoadState('networkidle')
}

/** Which of the sample photos is shown, as its place in the lot's list. */
const shown = (where: Locator) =>
  where.getByRole('img').evaluate((image: HTMLImageElement) => /sample-\d+-(\d)-/.exec(image.src)?.[1])

const scroll = (page: Page) =>
  view(page).evaluate((element) => ({
    left: element.scrollLeft,
    top: element.scrollTop,
    right: element.scrollWidth - element.clientWidth,
    bottom: element.scrollHeight - element.clientHeight,
  }))

/** Presses a key until the view stops moving, and says how many presses moved it. */
async function pressToEdge(page: Page, key: string) {
  let moves = 0
  for (let press = 0; press < 60; press++) {
    const before = await scroll(page)
    await page.keyboard.press(key)
    const after = await scroll(page)
    if (after.left === before.left && after.top === before.top) return moves
    moves++
  }
  throw new Error(`${key} never reached an edge`)
}

test.beforeEach(() => {
  sql('TRUNCATE users, rate_limits CASCADE')
  loadSampleData()
})

test('next and previous move through the photos, and the place moves with them', async ({ page }) => {
  await open(page, 1308)
  const dialog = lot(page, porsche)
  await expect(dialog.getByText('1 of 4', { exact: true })).toBeVisible()
  expect(await shown(dialog)).toBe('1')
  for (const place of [2, 3, 4]) {
    await dialog.getByRole('button', { name: 'Next photo' }).click()
    await expect(dialog.getByText(`${place} of 4`, { exact: true })).toBeVisible()
    expect(await shown(dialog)).toBe(String(place))
    await expect(dialog.getByRole('img', { name: `${porsche}, photo ${place} of 4` })).toBeVisible()
  }
  await dialog.getByRole('button', { name: 'Previous photo' }).click()
  await expect(dialog.getByText('3 of 4', { exact: true })).toBeVisible()
  expect(await shown(dialog)).toBe('3')
  // The photo loads, so it is the resized copy the API names.
  await expect
    .poll(() => dialog.getByRole('img').evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBeGreaterThan(0)
})

test('next on the last photo and previous on the first wrap round', async ({ page }) => {
  await open(page, 1308)
  const dialog = lot(page, porsche)
  await dialog.getByRole('button', { name: 'Previous photo' }).click()
  await expect(dialog.getByText('4 of 4', { exact: true })).toBeVisible()
  expect(await shown(dialog)).toBe('4')
  await dialog.getByRole('button', { name: 'Next photo' }).click()
  await expect(dialog.getByText('1 of 4', { exact: true })).toBeVisible()
  expect(await shown(dialog)).toBe('1')
})

test('a lot with one photo has no place or photo buttons, and still zooms', async ({ page }) => {
  await open(page, 1268)
  const dialog = lot(page, leica)
  await expect(dialog.getByRole('img', { name: leica })).toBeVisible()
  await expect(dialog.getByText(/^\d+ of \d+$/)).toHaveCount(0)
  await expect(dialog.getByRole('button', { name: /(Previous|Next) photo/ })).toHaveCount(0)
  await dialog.getByRole('button', { name: 'Zoom photo' }).click()
  await expect(zoomed(page)).toBeVisible()
  await expect(zoomed(page)).toHaveAccessibleName('Photo, zoomed')
  await expect(zoomed(page).getByRole('heading', { name: leica })).toBeVisible()
  await expect(view(page).getByRole('img', { name: leica })).toBeVisible()
  await expect(zoomed(page).getByText(/^\d+ of \d+$/)).toHaveCount(0)
  await expect(zoomed(page).getByRole('button', { name: /(Previous|Next) photo/ })).toHaveCount(0)
})

test('zoom shows the current photo, and dragging and the arrow keys move it to each edge', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await open(page, 1308)
  const dialog = lot(page, porsche)
  await dialog.getByRole('button', { name: 'Next photo' }).click()
  await dialog.getByRole('button', { name: 'Zoom photo' }).click()
  await expect(zoomed(page)).toHaveAccessibleName('Photo 2 of 4, zoomed')
  await expect(zoomed(page).getByRole('heading', { name: porsche })).toBeVisible()
  await expect(zoomed(page)).toContainText('Drag the photo, or use the arrow keys, to look around.')
  await expect(zoomed(page).getByText('2 of 4', { exact: true })).toBeVisible()
  expect(await shown(view(page))).toBe('2')

  // Enlarged: the photo is bigger than its view both ways, and starts in the middle.
  const start = await scroll(page)
  expect(start.right).toBeGreaterThan(100)
  expect(start.bottom).toBeGreaterThan(100)
  expect(start.left).toBeCloseTo(start.right / 2, -1)
  expect(start.top).toBeCloseTo(start.bottom / 2, -1)

  // The arrow keys work as soon as it opens, and each stops at its edge.
  expect(await pressToEdge(page, 'ArrowRight')).toBeGreaterThan(1)
  expect((await scroll(page)).left).toBe(start.right)
  expect(await pressToEdge(page, 'ArrowDown')).toBeGreaterThan(1)
  expect((await scroll(page)).top).toBe(start.bottom)
  expect(await pressToEdge(page, 'ArrowLeft')).toBeGreaterThan(1)
  expect((await scroll(page)).left).toBe(0)
  expect(await pressToEdge(page, 'ArrowUp')).toBeGreaterThan(1)
  expect((await scroll(page)).top).toBe(0)

  // Dragging moves the photo with the pointer: left and up shows more of the right and bottom.
  const box = (await view(page).boundingBox())!
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2]
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.mouse.move(x - 60, y - 40, { steps: 5 })
  await page.mouse.up()
  const dragged = await scroll(page)
  expect(dragged.left).toBeCloseTo(60, -1)
  expect(dragged.top).toBeCloseTo(40, -1)
  // A long drag stops at the far edges.
  await page.mouse.move(box.x + box.width - 5, box.y + box.height - 5)
  await page.mouse.down()
  await page.mouse.move(box.x + 5, box.y + 5, { steps: 5 })
  await page.mouse.move(box.x - 2000, box.y - 2000, { steps: 5 })
  await page.mouse.up()
  expect(await scroll(page)).toMatchObject({ left: start.right, top: start.bottom })
  // The drag moved the photo and nothing else: the zoom is still open.
  await expect(zoomed(page)).toBeVisible()

  // The same buttons, here too.
  await zoomed(page).getByRole('button', { name: 'Next photo' }).click()
  await expect(zoomed(page)).toHaveAccessibleName('Photo 3 of 4, zoomed')
  await expect(zoomed(page).getByText('3 of 4', { exact: true })).toBeVisible()
  expect(await shown(view(page))).toBe('3')
  await zoomed(page).getByRole('button', { name: 'Previous photo' }).click()
  await zoomed(page).getByRole('button', { name: 'Previous photo' }).click()
  await zoomed(page).getByRole('button', { name: 'Previous photo' }).click()
  await expect(zoomed(page).getByText('4 of 4', { exact: true })).toBeVisible()

  // Closing returns to the lot on the same photo.
  await zoomed(page).getByRole('button', { name: 'Close' }).click()
  await expect(zoomed(page)).toHaveCount(0)
  await expect(dialog).toBeVisible()
  await expect(dialog.getByText('4 of 4', { exact: true })).toBeVisible()
  expect(await shown(dialog)).toBe('4')
})

test('Escape closes only the zoom, and focus returns to its button', async ({ page }) => {
  await open(page, 1308)
  const dialog = lot(page, porsche)
  const zoom = dialog.getByRole('button', { name: 'Zoom photo' })
  await zoom.focus()
  await page.keyboard.press('Enter')
  await expect(zoomed(page)).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(zoomed(page)).toHaveCount(0)
  await expect(dialog).toBeVisible()
  await expect(page).toHaveURL('/lots/1308')
  await expect(zoom).toBeFocused()

  // And again, opened with a click.
  await zoom.click()
  await expect(zoomed(page)).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(zoomed(page)).toHaveCount(0)
  await expect(dialog).toBeVisible()
  await expect(zoom).toBeFocused()
  await expect(page).toHaveURL('/lots/1308')
})

test('a photo that fails to load shows its description, and the buttons still work', async ({
  page,
}) => {
  await page.route('**/photos/**', (route) => route.abort())
  await open(page, 1308)
  const dialog = lot(page, porsche)
  await expect(dialog.getByText(`${porsche}, photo 1 of 4`, { exact: true })).toBeVisible()
  await dialog.getByRole('button', { name: 'Next photo' }).click()
  await expect(dialog.getByText('2 of 4', { exact: true })).toBeVisible()
  await expect(dialog.getByText(`${porsche}, photo 2 of 4`, { exact: true })).toBeVisible()
  await dialog.getByRole('button', { name: 'Zoom photo' }).click()
  await expect(zoomed(page).getByText(`${porsche}, photo 2 of 4`, { exact: true })).toBeVisible()
  await zoomed(page).getByRole('button', { name: 'Next photo' }).click()
  await expect(zoomed(page).getByText(`${porsche}, photo 3 of 4`, { exact: true })).toBeVisible()
  await zoomed(page).getByRole('button', { name: 'Close' }).click()
  await expect(dialog.getByText(`${porsche}, photo 3 of 4`, { exact: true })).toBeVisible()
})

/** Says which of the boxes overlap, and which button is under 44 pixels either way. */
async function layoutProblems(where: Locator, names: (string | RegExp)[], width: number) {
  const problems: string[] = []
  const boxes = []
  for (const name of names) {
    const found = where.getByRole('button', { name, exact: true }).or(where.getByText(name, { exact: true }))
    const box = (await found.boundingBox())!
    expect(box, `${width}: ${name}`).not.toBeNull()
    boxes.push({ name: String(name), ...box })
    const button = (await where.getByRole('button', { name, exact: true }).count()) > 0
    if (button && (box.width < 44 || box.height < 44)) {
      problems.push(`${width}: ${name} is ${box.width} by ${box.height}`)
    }
  }
  for (const [i, a] of boxes.entries()) {
    for (const b of boxes.slice(i + 1)) {
      const apart =
        a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y
      if (!apart) problems.push(`${width}: ${a.name} overlaps ${b.name}`)
    }
  }
  return problems
}

test('close, zoom and photo buttons never overlap and are 44 pixels, at 1280 and 390', async ({
  page,
}) => {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await open(page, 1308)
    const dialog = lot(page, porsche)
    await expect(dialog.getByText('1 of 4', { exact: true })).toBeVisible()
    const onLot = ['Close', `Watch ${porsche}`, 'Zoom photo', 'Previous photo', 'Next photo', '1 of 4']
    expect(await layoutProblems(dialog, onLot, width)).toEqual([])
    await checkScreen(page)

    await dialog.getByRole('button', { name: 'Zoom photo' }).click()
    await expect(zoomed(page)).toBeVisible()
    const onZoom = ['Close', 'Previous photo', 'Next photo', '1 of 4']
    expect(await layoutProblems(zoomed(page), onZoom, width)).toEqual([])
    // The close button is clear of the photo, and the photo is in view.
    const close = (await zoomed(page).getByRole('button', { name: 'Close' }).boundingBox())!
    const photo = (await view(page).boundingBox())!
    expect(close.y + close.height).toBeLessThanOrEqual(photo.y)
    await expect(view(page)).toBeInViewport({ ratio: 1 })
    await checkScreen(page)
    await page.keyboard.press('Escape')
    await expect(zoomed(page)).toHaveCount(0)
  }
})

/** How far apart, in pixels, the place's foot and the next button's foot are. */
async function footGap(where: Locator, place: string) {
  const placeBox = (await where.getByText(place, { exact: true }).boundingBox())!
  const next = (await where.getByRole('button', { name: 'Next photo' }).boundingBox())!
  return Math.abs(placeBox.y + placeBox.height - (next.y + next.height))
}

test('the place lines up with the photo buttons along the foot, as the mockup draws', async ({
  page,
}) => {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await open(page, 1308)
    const dialog = lot(page, porsche)
    await expect(dialog.getByText('1 of 4', { exact: true })).toBeVisible()
    expect(await footGap(dialog, '1 of 4'), `${width}: lot`).toBeLessThanOrEqual(1)

    await dialog.getByRole('button', { name: 'Zoom photo' }).click()
    await expect(zoomed(page)).toBeVisible()
    expect(await footGap(zoomed(page), '1 of 4'), `${width}: zoom`).toBeLessThanOrEqual(1)
    await page.keyboard.press('Escape')
    await expect(zoomed(page)).toHaveCount(0)
  }
})
