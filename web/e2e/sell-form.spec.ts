import { type ChildProcess, execFileSync, spawn } from 'node:child_process'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const failed = "That didn't go through. Try again."
const messages = {
  photos: 'Add 1 to 8 photos.',
  Title: 'Enter a title of up to 80 characters.',
  Description: 'Enter a description of up to 2,000 characters.',
  Category: 'Choose a category.',
  Location: "Enter the item's city and state.",
  'Starting price': 'Enter a price from $1 to $10,000.',
  Length: 'Choose a length.',
  'Start time': 'Choose a time within the next 7 days.',
}
type Label = Exclude<keyof typeof messages, 'photos'>

const api = { cwd: '../api' }
const main = (page: Page) => page.getByRole('main')
const field = (page: Page, label: Label) => main(page).getByLabel(label, { exact: true })
const radio = (page: Page, name: string) => main(page).getByRole('radio', { name, exact: true })
const addButton = (page: Page) => main(page).getByRole('button', { name: 'Add photos' })
const previewButton = (page: Page) => main(page).getByRole('button', { name: 'Preview' })
const dialog = (page: Page) => page.getByRole('dialog')
const alert = (page: Page) => main(page).getByRole('alert')

// The seller is in New York, and the computer that runs the tests may not be.
test.use({ timezoneId: 'America/New_York' })

let folder: string
let worker: ChildProcess

/** Runs a statement on the tests' own database. */
function runSql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], api)
}

/** Does something to the form, then waits until it has been saved. */
async function saving(page: Page, change: () => Promise<unknown>) {
  const saved = page.waitForResponse(
    (response) => response.request().method() === 'PUT' && response.ok(),
  )
  await change()
  await saved
}

/** A time this many minutes from now, as New York's clock shows it: 2026-12-20T19:05. */
const clock = (page: Page, minutes: number) =>
  page.evaluate((ahead) => {
    const at = new Date(Date.now() + ahead * 60_000)
    // That day's offset, because the clocks may change before then.
    return new Date(at.getTime() - at.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
  }, minutes)

async function addPhotos(page: Page, ...names: string[]) {
  const opening = page.waitForEvent('filechooser')
  await addButton(page).click()
  await (await opening).setFiles(names.map((name) => join(folder, name)))
  await expect(main(page).getByRole('img', { name: /^Photo \d$/ })).toHaveCount(names.length, {
    timeout: 20_000,
  })
}

async function fill(page: Page) {
  await field(page, 'Title').fill('Leica M6 Classic')
  await field(page, 'Description').fill('1986 body in black chrome.\nMeter tested.')
  await field(page, 'Category').selectOption('Cameras')
  await field(page, 'Location').fill('Minneapolis, MN')
  await field(page, 'Starting price').fill('$2,425.50')
  await field(page, 'Length').selectOption('3 days')
}

async function expectFilled(page: Page) {
  await expect(field(page, 'Title')).toHaveValue('Leica M6 Classic')
  await expect(field(page, 'Description')).toHaveValue('1986 body in black chrome.\nMeter tested.')
  await expect(field(page, 'Category')).toHaveValue('Cameras')
  await expect(field(page, 'Location')).toHaveValue('Minneapolis, MN')
  await expect(field(page, 'Starting price')).toHaveValue('$2,425.50')
  await expect(field(page, 'Length').locator('option:checked')).toHaveText('3 days')
}

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

async function open(page: Page) {
  await page.goto('/sell')
  await page.waitForLoadState('networkidle')
}

test.beforeAll(() => {
  folder = mkdtempSync(join(tmpdir(), 'lotline-form-'))
  const code = `
import pathlib, sys
from PIL import Image
for name, colour in (("front.jpg", "red"), ("back.jpg", "blue")):
    Image.new("RGB", (1200, 900), colour).save(pathlib.Path(sys.argv[1]) / name)
`
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, folder], api)
  worker = spawn('uv', ['run', '--quiet', 'python', '-m', 'app.worker'], {
    ...api,
    stdio: 'ignore',
  })
})

test.afterAll(async () => {
  const ended = new Promise((resolve) => worker.once('exit', resolve))
  worker.kill()
  await ended
  rmSync(folder, { recursive: true })
})

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  await signIn(context, baseURL!, 'theo@example.com')
})

test('a seller fills in every field, previews the lot and goes back to edit', async ({ page }) => {
  await open(page)
  await expect(radio(page, 'Now')).toBeChecked()
  await expect(field(page, 'Start time')).toHaveCount(0)
  await checkScreens(page)
  await addPhotos(page, 'front.jpg', 'back.jpg')
  await fill(page)
  await radio(page, 'At a set time').check()
  const start = await clock(page, 2 * 24 * 60)
  await field(page, 'Start time').fill(start)
  await checkScreens(page)

  await previewButton(page).click()
  const lot = dialog(page)
  await expect(lot).toHaveAccessibleName('Preview of Leica M6 Classic')
  await expect(lot.getByRole('heading', { name: 'Leica M6 Classic', exact: true })).toBeVisible()
  await expect(lot).toContainText('Cameras')
  await expect(lot).toContainText('$2,425.50')
  await expect(lot).toContainText('3 days')
  await expect(lot).toContainText('Minneapolis, MN')
  await expect(lot).toContainText('1986 body in black chrome.\nMeter tested.', {
    useInnerText: true,
  })
  const [, month, day, hour, minute] = start.split(/[-T:]/).map(Number)
  const name = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[month - 1]
  const clockTime = `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${hour < 12 ? 'AM' : 'PM'}`
  await expect(lot).toContainText(new RegExp(`Starts ${name} ${day}, ${clockTime} E[SD]T\\.`))

  const photo = lot.getByRole('img', { name: /^Photo/ })
  await expect(photo).toHaveAccessibleName('Photo 1 of Leica M6 Classic')
  const first = await photo.getAttribute('src')
  await lot.getByRole('button', { name: 'Next photo' }).click()
  await expect(photo).toHaveAccessibleName('Photo 2 of Leica M6 Classic')
  expect(await photo.getAttribute('src')).not.toEqual(first)
  await lot.getByRole('button', { name: 'Next photo' }).click()
  await expect(photo).toHaveAccessibleName('Photo 1 of Leica M6 Classic')
  await expect
    .poll(() => photo.evaluate((image) => (image as HTMLImageElement).naturalWidth))
    .toBeGreaterThan(0)
  await expect(lot.getByRole('button', { name: 'Publish' })).toBeVisible()
  await checkScreens(page)

  await lot.getByRole('button', { name: 'Edit' }).click()
  await expect(dialog(page)).toHaveCount(0)
  await expect(previewButton(page)).toBeFocused()
  await expectFilled(page)
  await expect(field(page, 'Start time')).toHaveValue(start)

  await page.reload()
  await expectFilled(page)
  await expect(radio(page, 'At a set time')).toBeChecked()
  await expect(field(page, 'Start time')).toHaveValue(start)
  await expect(main(page).getByRole('img', { name: /^Photo \d$/ })).toHaveCount(2)
})

test('what was typed is saved without choosing Preview', async ({ page }) => {
  await open(page)
  await saving(page, () => fill(page))
  await page.waitForLoadState('networkidle')
  await page.reload()
  await expectFilled(page)
  await expect(alert(page)).toHaveCount(0)

  // The same when coming back with the browser's own button.
  await page.waitForLoadState('networkidle')
  await saving(page, () => field(page, 'Title').fill('Leica M6'))
  await page.waitForLoadState('networkidle')
  await page.getByRole('link', { name: 'Lotline' }).click()
  await expect(page).toHaveURL('/')
  await page.goBack()
  await expect(field(page, 'Title')).toHaveValue('Leica M6')
})

test('an empty form shows every message and no preview', async ({ page }) => {
  await open(page)
  const left = (label: Label) =>
    field(page, label).evaluate((control) => control.getBoundingClientRect().left)
  await radio(page, 'At a set time').check()
  await previewButton(page).click()
  await expect(alert(page)).toHaveText(messages.photos)
  for (const [label, message] of Object.entries(messages)) {
    if (label === 'photos') continue
    await expect(field(page, label as Label)).toHaveAccessibleDescription(message)
    await expect(field(page, label as Label)).toHaveAttribute('aria-invalid', 'true')
  }
  await expect(addButton(page)).toBeFocused()
  await expect(dialog(page)).toHaveCount(0)
  // The Start choice stays (BUG-5), and the labels and fields line up (BUG-4).
  await expect(radio(page, 'Now')).toBeVisible()
  await expect(radio(page, 'At a set time')).toBeChecked()
  expect(await left('Description')).toEqual(await left('Title'))
  expect(await left('Start time')).toEqual(await left('Title'))
  const starts = await main(page)
    .locator('label, legend')
    .evaluateAll((all) =>
      all
        .filter((each) => /^(Photos|Title|Description|Category|Start|Start time)$/.test(each.textContent))
        .map((each) => each.getBoundingClientRect().left),
    )
  expect(starts).toHaveLength(6)
  expect(new Set(starts).size).toBe(1)
  await checkScreens(page)

  // A message goes once its field is right.
  await field(page, 'Title').fill('Leica M6 Classic')
  await expect(field(page, 'Title')).not.toHaveAttribute('aria-invalid')
  await expect(field(page, 'Location')).toHaveAttribute('aria-invalid', 'true')
  await addPhotos(page, 'front.jpg')
  await expect(alert(page)).toHaveCount(0)
})

test('only text within its limit and prices from $1 to $10,000 pass', async ({ page }) => {
  await open(page)
  const check = async (label: Label, value: string, passes: boolean) => {
    await field(page, label).fill(value)
    await previewButton(page).click()
    await expect(previewButton(page)).not.toHaveAttribute('aria-busy')
    // The photo is missing, so there is an answer to wait for and never a preview.
    await expect(alert(page)).toHaveText(messages.photos)
    if (passes) await expect(field(page, label)).not.toHaveAttribute('aria-invalid')
    else await expect(field(page, label)).toHaveAccessibleDescription(messages[label])
    await expect(field(page, label)).toHaveValue(value)
  }
  for (const [label, most] of [
    ['Title', 80],
    ['Description', 2000],
  ] as const) {
    await check(label, 'a'.repeat(most), true)
    await check(label, 'a'.repeat(most + 1), false)
  }
  // A city and state: 60 characters, then 61.
  await check('Location', `${'a'.repeat(56)}, OR`, true)
  await check('Location', `${'a'.repeat(57)}, OR`, false)
  for (const price of ['$1', '1', '$10,000', '10000.00', ' $19.99 ']) {
    await check('Starting price', price, true)
  }
  for (const price of ['$0.99', '$10,000.01', 'abc', '$5.005', '-5', '1,00']) {
    await check('Starting price', price, false)
  }
})

test('a wrong field shows its message, and the others are still saved', async ({ page }) => {
  await open(page)
  await saving(page, () => fill(page))
  await field(page, 'Title').fill('a'.repeat(81))
  await field(page, 'Location').fill('Duluth, MN')
  await expect(field(page, 'Title')).toHaveAccessibleDescription(messages.Title)
  await page.waitForLoadState('networkidle')
  await page.reload()
  await expect(field(page, 'Location')).toHaveValue('Duluth, MN')
  await expect(field(page, 'Starting price')).toHaveValue('$2,425.50')
})

test('a wrong value never replaces the last right one', async ({ page }) => {
  await open(page)
  await saving(page, () => fill(page))
  for (const [label, wrong] of [
    ['Title', 'a'.repeat(81)],
    ['Description', 'a'.repeat(2001)],
    ['Location', 'a'.repeat(61)],
    ['Starting price', '$5.005'],
  ] as const) {
    await saving(page, () => field(page, label).fill(wrong))
    await expect(field(page, label)).toHaveAccessibleDescription(messages[label])
    await expect(field(page, label)).toHaveValue(wrong)
  }
  await page.reload()
  await expectFilled(page)

  // An emptied field is a gap, not a wrong value, so it is saved empty.
  await page.waitForLoadState('networkidle')
  await saving(page, () => field(page, 'Description').fill(''))
  await page.reload()
  await expect(field(page, 'Description')).toHaveValue('')
  await expect(field(page, 'Title')).toHaveValue('Leica M6 Classic')
})

test('a message stays until its field is right', async ({ page }) => {
  await open(page)
  // The form asks for the page again once it has dealt with the answer to a save.
  const settled = async (change: () => Promise<unknown>) => {
    const refreshed = page.waitForResponse((response) => response.url().includes('/sell?_rsc='))
    await saving(page, change)
    await refreshed
  }
  await field(page, 'Starting price').fill('abc')
  await previewButton(page).click()
  await expect(alert(page)).toHaveText(messages.photos)
  for (const price of ['$5.005', '']) {
    await settled(() => field(page, 'Starting price').fill(price))
    await expect(field(page, 'Starting price')).toHaveAccessibleDescription(
      messages['Starting price'],
    )
  }
  await settled(() => field(page, 'Starting price').fill('$5'))
  await expect(field(page, 'Starting price')).not.toHaveAttribute('aria-invalid')
})

test('the message to wait for a photo goes once the photo is ready', async ({ page }) => {
  await open(page)
  // Its file never comes, so the worker leaves it waiting.
  runSql(
    'INSERT INTO listing_photos (listing_id, position, upload_key) ' +
      "SELECT listings.id, 1, 'uploads/waiting' FROM listings JOIN users ON users.id = seller_id " +
      "WHERE email = 'theo@example.com' AND status = 'draft'",
  )
  await open(page)
  await previewButton(page).click()
  await expect(alert(page)).toHaveText('Wait until every photo is added.')
  runSql(
    "UPDATE listing_photos SET checked_at = now(), small_key = 'a', medium_key = 'b', " +
      "large_key = 'c' WHERE upload_key = 'uploads/waiting'",
  )
  await expect(main(page).getByRole('img', { name: 'Photo 1' })).toHaveCount(1)
  await expect(alert(page)).toHaveCount(0)
  await expect(field(page, 'Title')).toHaveAttribute('aria-invalid', 'true')
})

test('a set start must be within the next 7 days', async ({ page }) => {
  await open(page)
  await addPhotos(page, 'front.jpg')
  await fill(page)
  await radio(page, 'At a set time').check()
  const week = 7 * 24 * 60
  // Over an hour past 7 days, because a time in the hour the clocks repeat is read as the earlier one.
  for (const minutes of [-1, week + 62]) {
    await field(page, 'Start time').fill(await clock(page, minutes))
    await previewButton(page).click()
    await expect(field(page, 'Start time')).toHaveAccessibleDescription(messages['Start time'])
    await expect(field(page, 'Start time')).toBeFocused()
    await expect(dialog(page)).toHaveCount(0)
    await saving(page, () => field(page, 'Start time').fill(''))
  }
  // A whole minute, so just under 7 days.
  await field(page, 'Start time').fill(await clock(page, week))
  await previewButton(page).click()
  await expect(dialog(page)).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(dialog(page)).toHaveCount(0)

  // Now needs no time, and the preview says so.
  await radio(page, 'Now').check()
  await previewButton(page).click()
  await expect(dialog(page)).toContainText('Starts when you publish.')
})

test('a save that fails says so and keeps what was typed', async ({ page }) => {
  await open(page)
  await page.route('**/api/listing-drafts/**', (route) => route.abort())
  await fill(page)
  await expect(alert(page)).toHaveText(failed)
  await previewButton(page).click()
  await expect(previewButton(page)).not.toHaveAttribute('aria-busy')
  await expect(alert(page)).toHaveText(failed)
  await expect(dialog(page)).toHaveCount(0)
  await expectFilled(page)
  await page.unroute('**/api/listing-drafts/**')
  await previewButton(page).click()
  await expect(alert(page)).toHaveText(messages.photos)
  await page.reload()
  await expectFilled(page)
})

test('another seller does not see the draft', async ({ page, context, baseURL }) => {
  await open(page)
  await saving(page, () => fill(page))
  await context.clearCookies()
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page)
  await expect(field(page, 'Title')).toHaveValue('')
})

test('the Sell form offers the seven categories, in the category row\'s order (STR-68)', async ({ page }) => {
  await open(page)
  await expect(field(page, 'Category').locator('option')).toHaveText([
    'Choose',
    'Watches',
    'Cameras',
    'Design',
    'Fashion',
    'Cars',
    'Music',
    'Other',
  ])
  await field(page, 'Category').selectOption('Fashion')
  await expect(field(page, 'Category')).toHaveValue('Fashion')
})
