import { type ChildProcess, execFileSync, spawn } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const failed = "That didn't go through. Try again."
const wrongFile = 'Use JPEG, PNG or HEIC files up to 10 MB.'
const tooMany = 'Add 1 to 8 photos.'

const api = { cwd: '../api' }
const main = (page: Page) => page.getByRole('main')
const photos = (page: Page) => main(page).getByRole('img', { name: /^Photo \d$/ })
const addButton = (page: Page) => main(page).getByRole('button', { name: 'Add photos' })
const remove = (page: Page, number: number) =>
  main(page).getByRole('button', { name: `Remove photo ${number}` })
// Next.js keeps an empty alert of its own outside `main`.
const alert = (page: Page) => main(page).getByRole('alert')

let folder: string
let worker: ChildProcess

/** Runs a statement on the tests' own database. */
function runSql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], api)
}

const file = (name: string) => join(folder, name)

/** Chooses files as the browser's own window for it does. */
async function choose(page: Page, ...names: string[]) {
  const opening = page.waitForEvent('filechooser')
  await addButton(page).click()
  await (await opening).setFiles(names.map(file))
}

/** The photos shown, once each one's copy has loaded. */
async function addresses(page: Page, count: number) {
  await expect(photos(page)).toHaveCount(count, { timeout: 20_000 })
  await expect
    .poll(() =>
      photos(page).evaluateAll((all) =>
        all.every((image) => (image as HTMLImageElement).naturalWidth === 400),
      ),
    )
    .toBe(true)
  return photos(page).evaluateAll((all) => all.map((image) => (image as HTMLImageElement).src))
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
  folder = mkdtempSync(join(tmpdir(), 'lotline-photos-'))
  const code = `
import pathlib, pillow_heif, sys
from PIL import Image
pillow_heif.register_heif_opener()
folder = pathlib.Path(sys.argv[1])
for number, (name, colour) in enumerate(
    [("camera.jpg", "red"), ("lens.png", "green"), ("IMG_1.HEIC", "blue")]
    + [(f"{n}.jpg", (n * 25, 90, 90)) for n in range(1, 10)]
):
    Image.new("RGB", (1200, 900), colour).save(folder / name)
`
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, folder], api)
  writeFileSync(file('terms.pdf'), '%PDF-1.7')
  writeFileSync(file('huge.jpg'), Buffer.alloc(11 * 1024 * 1024))
  writeFileSync(file('notes.jpg'), 'This is a text file.')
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

test('a seller adds a JPEG, a PNG and a HEIC, and each appears', async ({ page }) => {
  await page.goto('/')
  await page
    .getByRole('navigation', { name: 'Main' })
    .getByRole('link', { name: 'Sell', exact: true })
    .click()
  await expect(page).toHaveURL('/sell')
  await expect(page).toHaveTitle('Sell an item · Lotline')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Sell an item')
  await expect(main(page)).toContainText('1 to 8 photos. JPEG, PNG or HEIC, up to 10 MB each.')
  await expect(photos(page)).toHaveCount(0)
  await page.waitForLoadState('networkidle')
  await checkScreens(page)

  await choose(page, 'camera.jpg', 'lens.png', 'IMG_1.HEIC')
  const shown = await addresses(page, 3)
  await expect(alert(page)).toHaveCount(0)
  await checkScreens(page)

  await page.reload()
  expect(await addresses(page, 3)).toEqual(shown)
})

test('a HEIC whose type the browser does not know is added', async ({ page }) => {
  await open(page)
  // Firefox and Chrome on some computers leave the type empty.
  await page.evaluate(() => {
    Object.defineProperty(File.prototype, 'type', { get: () => '' })
  })
  await choose(page, 'IMG_1.HEIC')
  await addresses(page, 1)
})

test('a PDF and an 11 MB JPEG show the message and are not sent', async ({ page }) => {
  const sent: string[] = []
  page.on('request', (request) => {
    if (request.method() === 'PUT') sent.push(request.url())
  })
  await open(page)
  const look = () =>
    addButton(page).evaluate((button) => {
      const { width, height } = button.getBoundingClientRect()
      const { borderRadius, borderColor, backgroundColor, color } = getComputedStyle(button)
      return { width, height, borderRadius, borderColor, backgroundColor, color }
    })
  await page.mouse.move(0, 0)
  const before = await look()
  for (const name of ['terms.pdf', 'huge.jpg']) {
    await choose(page, name)
    await expect(alert(page)).toHaveText(wrongFile)
    await expect(addButton(page)).toHaveAccessibleDescription(new RegExp(wrongFile))
    await expect(addButton(page)).not.toHaveAttribute('aria-busy')
  }
  await page.mouse.move(0, 0)
  // One look with and without an error (BUG-5).
  expect(await look()).toEqual(before)
  expect(sent).toEqual([])
  await checkScreens(page)

  // The good one of two is still added, and the message stays.
  await choose(page, 'terms.pdf', 'camera.jpg')
  await addresses(page, 1)
  await expect(alert(page)).toHaveText(wrongFile)
  await choose(page, 'lens.png')
  await addresses(page, 2)
  await expect(alert(page)).toHaveCount(0)
})

test('a text file named .jpg is refused after it is sent', async ({ page }) => {
  await open(page)
  await choose(page, 'camera.jpg', 'notes.jpg')
  await expect(alert(page)).toHaveText(wrongFile, { timeout: 20_000 })
  await addresses(page, 1)
  await expect(main(page)).toContainText("Photo 2 can't be used")
  await checkScreens(page)

  // It says so after a reload too, until the file is removed.
  await page.reload()
  await page.waitForLoadState('networkidle')
  await expect(alert(page)).toHaveText(wrongFile)
  await remove(page, 2).click()
  await expect(alert(page)).toHaveCount(0)
  await expect(main(page)).not.toContainText("can't be used")
  await addresses(page, 1)
})

test('a ninth photo is refused', async ({ page }) => {
  await open(page)
  await choose(page, ...[1, 2, 3, 4, 5, 6, 7, 8].map((number) => `${number}.jpg`))
  const eight = await addresses(page, 8)
  await expect(alert(page)).toHaveCount(0)
  await choose(page, '9.jpg')
  await expect(alert(page)).toHaveText(tooMany)
  expect(await addresses(page, 8)).toEqual(eight)
  await checkScreens(page)
})

test('a removed photo stays gone, and the rest keep their order', async ({ page }) => {
  await open(page)
  await choose(page, '1.jpg', '2.jpg', '3.jpg')
  const [first, , third] = await addresses(page, 3)
  await remove(page, 2).click()
  await expect(photos(page)).toHaveCount(2)
  await expect(addButton(page)).toBeFocused()
  expect(await addresses(page, 2)).toEqual([first, third])
  await page.reload()
  expect(await addresses(page, 2)).toEqual([first, third])

  // The same when coming back with the browser's own button.
  await page.getByRole('link', { name: 'Lotline' }).click()
  await expect(page).toHaveURL('/')
  await page.goBack()
  expect(await addresses(page, 2)).toEqual([first, third])
})

test('an upload that fails midway says so, and the other photos stay', async ({ page }) => {
  await open(page)
  await choose(page, '1.jpg')
  const before = await addresses(page, 1)

  await page.route('**/r2/**', (route) =>
    route.request().method() === 'PUT' ? route.abort() : route.continue(),
  )
  await choose(page, '2.jpg')
  await expect(alert(page)).toHaveText(failed)
  expect(await addresses(page, 1)).toEqual(before)
  await expect(main(page)).not.toContainText('Adding photo')
  await checkScreens(page)
  await page.unroute('**/r2/**')

  await page.reload()
  expect(await addresses(page, 1)).toEqual(before)
  await page.waitForLoadState('networkidle')
  await choose(page, '2.jpg')
  expect((await addresses(page, 2))[0]).toEqual(before[0])
  await expect(alert(page)).toHaveCount(0)
})

test('a photo that cannot be removed stays, with the message', async ({ page }) => {
  await open(page)
  await choose(page, '1.jpg')
  await addresses(page, 1)
  await page.route('**/api/listings/**', (route) => route.abort())
  await remove(page, 1).click()
  await expect(alert(page)).toHaveText(failed)
  await addresses(page, 1)
})

test('an unconfirmed seller is asked to confirm, and can send the link again', async ({ page }) => {
  runSql("UPDATE users SET email_confirmed_at = NULL WHERE email = 'theo@example.com'")
  await open(page)
  await expect(main(page).getByRole('status')).toHaveText('Confirm your email to bid or sell.')
  await expect(addButton(page)).toHaveCount(0)
  await checkScreens(page)
  await main(page).getByRole('button', { name: 'Send again' }).click()
  await expect(main(page)).toContainText('We sent a new link.')
})

test('a suspended seller is told so', async ({ page }) => {
  runSql("UPDATE users SET suspended_at = now() WHERE email = 'theo@example.com'")
  await open(page)
  await expect(alert(page)).toHaveText('Your account is suspended.')
  await expect(addButton(page)).toHaveCount(0)
  await checkScreens(page)
})

test('each seller sees only their own draft, and a visitor signs in first', async ({
  page,
  context,
  baseURL,
}) => {
  await open(page)
  await choose(page, '1.jpg')
  await addresses(page, 1)
  await context.clearCookies()
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page)
  await expect(addButton(page)).toBeVisible()
  await expect(photos(page)).toHaveCount(0)
  await context.clearCookies()
  await page.goto('/sell')
  await expect(page).toHaveURL('/sign-in')
})
