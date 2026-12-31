import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-85, BUG-393: on a phone, the lot's Close stays clear of Zoom and the photo's other buttons at
// every scroll position, as at the top (b-suspended, s-lot; REQ-14 AC4, "Watch, close, zoom and
// the photo buttons never overlap"). Lot 1268 is Theo's, with one photo.

const leica = 'Leica M6 Classic'

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], { cwd: '../api' })
}

const lot = (page: Page) => page.getByRole('dialog', { name: leica })

/** Signs in as the lot's seller, or as a suspended bidder. */
async function signInAs(page: Page, baseURL: string, who: 'seller' | 'suspended bidder') {
  if (who === 'suspended bidder') sql("UPDATE users SET suspended_at = now() WHERE email = 'priya@example.com'")
  await signIn(page.context(), baseURL, who === 'seller' ? 'theo@example.com' : 'priya@example.com')
}

async function open(page: Page) {
  await page.goto('/lots/1268')
  await expect(lot(page).getByRole('button', { name: 'Zoom photo' })).toBeVisible()
}

/**
 * Scrolls the lot's content to `top` (or its end), waits two frames, and says where Close and each
 * of the photo's buttons are, whether any meets Close, and what is under each button's centre.
 */
function at(page: Page, top: number | 'end') {
  return lot(page).evaluate(async (dialog, top) => {
    const content = [...dialog.querySelectorAll('*')].find(
      (element) => /auto|scroll/.test(getComputedStyle(element).overflowY) && element.scrollHeight > element.clientHeight,
    )
    if (content) content.scrollTo(0, top === 'end' ? content.scrollHeight : top)
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
    const close = dialog.querySelector(':scope > * > button[aria-label="Close"]')!
    const box = close.getBoundingClientRect()
    const names = ['Zoom photo', 'Previous photo', 'Next photo']
    const buttons = [...dialog.querySelectorAll('button')].filter((button) =>
      names.includes(button.getAttribute('aria-label') ?? ''),
    )
    const meets: string[] = []
    const covered: string[] = []
    const shown = (content ?? dialog).getBoundingClientRect()
    for (const button of buttons) {
      const own = button.getBoundingClientRect()
      const name = button.getAttribute('aria-label')!
      if (own.left < box.right && box.left < own.right && own.top < box.bottom && box.top < own.bottom) meets.push(name)
      // A button scrolled out of the content's view has nothing of its own under its centre.
      const [x, y] = [own.left + own.width / 2, own.top + own.height / 2]
      if (y < shown.top || y > shown.bottom) continue
      const centre = document.elementFromPoint(x, y)
      if (!centre || !button.contains(centre)) covered.push(name)
    }
    return { scrolled: content?.scrollTop ?? 0, meets, covered }
  }, top)
}

/** Every 4 pixels from the top to the end, the positions where a photo button meets Close. */
function sweep(page: Page) {
  return lot(page).evaluate(async (dialog) => {
    const content = [...dialog.querySelectorAll('*')].find(
      (element) => /auto|scroll/.test(getComputedStyle(element).overflowY) && element.scrollHeight > element.clientHeight,
    )!
    const close = dialog.querySelector(':scope > * > button[aria-label="Close"]')!
    const zoom = dialog.querySelector('button[aria-label="Zoom photo"]')!
    const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
    const overlaps: number[] = []
    for (let top = 0; top <= content.scrollHeight - content.clientHeight + 4; top += 4) {
      content.scrollTo(0, top)
      await frame()
      const [one, other] = [close.getBoundingClientRect(), zoom.getBoundingClientRect()]
      if (one.left < other.right && other.left < one.right && one.top < other.bottom && other.top < one.bottom) {
        overlaps.push(content.scrollTop)
      }
    }
    content.scrollTo(0, 0)
    return overlaps
  })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

for (const [width, height] of [
  [390, 844],
  [390, 1000],
]) {
  for (const who of ['suspended bidder', 'seller'] as const) {
    test(`at ${width} by ${height}, as a ${who}, Close never meets Zoom as the lot scrolls`, async ({
      page,
      baseURL,
    }) => {
      await page.setViewportSize({ width, height })
      await signInAs(page, baseURL!, who)
      await open(page)

      // The photo's row keeps clear once the page has come to life and heard the scroll.
      await expect
        .poll(async () => {
          const { scrolled, meets, covered } = await at(page, 197)
          return { lotScrolls: scrolled > 0, meets, covered }
        })
        .toEqual({ lotScrolls: true, meets: [], covered: [] })

      const end = await at(page, 'end')
      expect(end.meets, `at the end, ${end.scrolled}`).toEqual([])
      expect(end.covered, `at the end, ${end.scrolled}`).toEqual([])

      expect(await sweep(page), 'scroll positions where Close meets Zoom').toEqual([])

      // Zoom's centre selects Zoom.
      await at(page, 197)
      await lot(page).getByRole('button', { name: 'Zoom photo' }).click()
      await expect(page.getByRole('dialog', { name: /zoomed$/ })).toBeVisible()
      await expect(lot(page)).toBeVisible()
    })
  }
}

for (const [width, height] of [
  [390, 844],
  [1280, 800],
]) {
  test(`at ${width} by ${height}, at the top, Close and Zoom are apart as before`, async ({ page, baseURL }) => {
    await page.setViewportSize({ width, height })
    await signInAs(page, baseURL!, 'seller')
    await open(page)
    const top = await at(page, 0)
    expect(top.scrolled).toBe(0)
    expect(top.meets).toEqual([])
    expect(top.covered).toEqual([])
    // As drawn: Close at the photo's top right corner on a phone, Zoom at its foot.
    const close = (await lot(page).getByRole('button', { name: 'Close' }).first().boundingBox())!
    const zoom = (await lot(page).getByRole('button', { name: 'Zoom photo' }).boundingBox())!
    const photo = (await lot(page).getByRole('img', { name: leica }).boundingBox())!
    expect(zoom.x + zoom.width).toBeCloseTo(photo.x + photo.width - 8, 0)
    if (width === 390) {
      expect(close.x + close.width).toBeCloseTo(photo.x + photo.width - 8, 0)
      expect(close.y).toBeCloseTo(photo.y + 8, 0)
    }
  })
}

// The Sell form's preview is a lot-size dialog too, with Previous and Next photo at its photo's
// foot, in Close's column on a phone (review of STR-85, finding 2).
test('at 390 by 844, the preview of a draft with two photos keeps its photo buttons clear of Close', async ({
  page,
  baseURL,
}) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await signIn(page.context(), baseURL!, 'theo@example.com')
  await page.goto('/sell')
  await expect(page.getByRole('main').getByRole('button', { name: 'Preview' })).toBeVisible()
  const description = 'A long description that runs over many lines on a phone. '.repeat(30)
  sql(
    `UPDATE listings SET title = '${leica}', description = '${description}', category = 'Cameras', ` +
      "location = 'Minneapolis, MN', starting_price_cents = 242500, length_days = 3 WHERE status = 'draft'",
  )
  sql(
    'INSERT INTO listing_photos (listing_id, position, upload_key, checked_at, small_key, medium_key, ' +
      "large_key) SELECT draft.id, place, 'uploads/test-' || place, now(), small_key, medium_key, large_key " +
      'FROM listings draft, listing_photos JOIN listings lot ON lot.id = listing_id, ' +
      "generate_series(1, 2) AS place WHERE draft.status = 'draft' AND lot.lot_number = 1268",
  )
  await page.reload()
  const preview = page.getByRole('dialog', { name: `Preview of ${leica}` })
  // The button works once the form has come to life.
  await expect(async () => {
    await page.getByRole('main').getByRole('button', { name: 'Preview' }).click()
    await expect(preview).toBeVisible({ timeout: 1000 })
  }).toPass()
  await expect(preview.getByRole('button', { name: 'Next photo' })).toBeVisible()

  const result = await preview.evaluate(async (dialog) => {
    const content = [...dialog.querySelectorAll('*')].find(
      (element) => /auto|scroll/.test(getComputedStyle(element).overflowY) && element.scrollHeight > element.clientHeight,
    )!
    const close = dialog.querySelector(':scope > * > button[aria-label="Close"]')!
    const buttons = [...dialog.querySelectorAll('button')].filter((button) =>
      ['Previous photo', 'Next photo'].includes(button.getAttribute('aria-label') ?? ''),
    )
    const frame = () => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
    const meets: string[] = []
    const covered: string[] = []
    const end = content.scrollHeight - content.clientHeight
    for (let top = 0; top <= end + 4; top += 4) {
      content.scrollTo(0, top)
      await frame()
      const box = close.getBoundingClientRect()
      const shown = content.getBoundingClientRect()
      for (const button of buttons) {
        const own = button.getBoundingClientRect()
        const name = `${button.getAttribute('aria-label')} at ${content.scrollTop}`
        if (own.left < box.right && box.left < own.right && own.top < box.bottom && box.top < own.bottom) meets.push(name)
        const [x, y] = [own.left + own.width / 2, own.top + own.height / 2]
        if (y < shown.top || y > shown.bottom) continue
        const centre = document.elementFromPoint(x, y)
        if (!centre || !button.contains(centre)) covered.push(name)
      }
    }
    content.scrollTo(0, 0)
    return { end, meets, covered }
  })
  // The photo's foot passes Close's height as it scrolls.
  expect(result.end, 'the preview scrolls past the photo').toBeGreaterThan(400)
  expect(result.meets).toEqual([])
  expect(result.covered).toEqual([])
})
