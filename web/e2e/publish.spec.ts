import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const failed = "That didn't go through. Try again."

const dialog = (page: Page) => page.getByRole('dialog')
const publishButton = (page: Page) => dialog(page).getByRole('button', { name: 'Publish' })

// The seller is in New York, and the computer that runs the tests may not be.
test.use({ timezoneId: 'America/New_York' })

/** Runs a statement on the tests' own database, and returns the first column of its rows. */
function sql(statement: string): string[] {
  const code =
    'import json, os, psycopg, sys\n' +
    'rows = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
    'print(json.dumps([str(row[0]) for row in rows] if rows.description else []))'
  return JSON.parse(
    execFileSync('uv', ['run', '--quiet', 'python', '-c', code, statement], {
      cwd: '../api',
      encoding: 'utf8',
    }),
  )
}

/** Opens the preview of a whole draft. `start` is in SQL. */
async function preview(page: Page, start = 'NULL') {
  await page.goto('/sell')
  sql(
    "UPDATE listings SET title = 'Leica M6 Classic', description = '1986 body in black chrome.', " +
      "category = 'Cameras', location = 'Minneapolis, MN', starting_price_cents = 242500, " +
      `length_days = 3, starts_at = ${start} WHERE status = 'draft'`,
  )
  sql(
    'INSERT INTO listing_photos (listing_id, position, upload_key, checked_at, small_key, ' +
      "medium_key, large_key) SELECT draft.id, 1, 'uploads/test', now(), small_key, medium_key, " +
      'large_key FROM listings draft, listing_photos JOIN listings lot ON lot.id = listing_id ' +
      "WHERE draft.status = 'draft' AND lot.lot_number = 1268",
  )
  await page.reload()
  await page.waitForLoadState('networkidle')
  await page.getByRole('main').getByRole('button', { name: 'Preview' }).click()
  await expect(publishButton(page)).toBeVisible()
}

/** The lots that are not the sample data's. */
const newLots = () => sql('SELECT lot_number FROM listings WHERE lot_number > 2000')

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

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  await signIn(context, baseURL!, 'theo@example.com')
})

test('a seller publishes with Now, and the next listing starts empty', async ({ page }) => {
  await preview(page)
  await checkScreens(page)
  await publishButton(page).click()
  await expect(dialog(page)).toHaveAccessibleName('Your listing is published')
  const [lot] = newLots()
  await expect(dialog(page)).toContainText('Live')
  await expect(dialog(page)).toContainText(`Leica M6 Classic · Lot ${lot} · Started `)
  await checkScreens(page)

  await dialog(page).getByRole('button', { name: 'Close' }).click()
  await expect(dialog(page)).toHaveCount(0)
  await expect(page).toHaveURL('/')
  // What was published is no longer a draft, even with the browser's own button.
  await page.goBack()
  await expect(page).toHaveURL('/sell')
  const title = page.getByRole('main').getByLabel('Title', { exact: true })
  await expect(title).toHaveValue('')
  const saved = page.waitForResponse((response) => response.request().method() === 'PUT')
  await title.fill('Minolta CLE')
  expect((await saved).status()).toBe(200)
  expect(newLots()).toEqual([lot])
})

test('a later start is Scheduled, at the same time as the preview said', async ({ page }) => {
  // Whole minutes, as the form gives them.
  await preview(page, "date_trunc('minute', now()) + interval '2 days'")
  const start = (await dialog(page).textContent())!.match(/Starts (.+? E[SD]T)\./)![1]
  await publishButton(page).click()
  await expect(dialog(page)).toHaveAccessibleName('Your listing is published')
  await expect(dialog(page)).toContainText('Scheduled')
  await expect(dialog(page)).toContainText(
    `Leica M6 Classic · Lot ${newLots()[0]} · Starts ${start}`,
  )
  await checkScreens(page)
})

test('a double click publishes once', async ({ page }) => {
  await preview(page)
  let sent = 0
  await page.route('**/publish', async (route) => {
    sent += 1
    await new Promise((resolve) => setTimeout(resolve, 500))
    await route.continue()
  })
  await publishButton(page).dblclick()
  await expect(publishButton(page)).toHaveAttribute('aria-busy', 'true')
  await expect(dialog(page)).toHaveAccessibleName('Your listing is published')
  expect(sent).toBe(1)
  expect(newLots()).toHaveLength(1)
})

test('a start that passed during the preview is refused, and the draft stays', async ({ page }) => {
  await preview(page, "now() + interval '1 hour'")
  sql("UPDATE listings SET starts_at = now() - interval '1 minute' WHERE status = 'draft'")
  await publishButton(page).click()
  await expect(dialog(page).getByRole('alert')).toHaveText('Choose a time within the next 7 days.')
  await checkScreens(page)
  expect(newLots()).toEqual([])
  await dialog(page).getByRole('button', { name: 'Edit' }).click()
  await expect(dialog(page)).toHaveCount(0)
  await page.reload()
  await expect(page.getByRole('main').getByLabel('Title', { exact: true })).toHaveValue(
    'Leica M6 Classic',
  )
})

test('a photo that is not ready is refused, and the draft stays', async ({ page }) => {
  await preview(page)
  sql(
    'INSERT INTO listing_photos (listing_id, position, upload_key, checked_at) ' +
      "SELECT id, 2, 'uploads/refused', now() FROM listings WHERE status = 'draft'",
  )
  await publishButton(page).click()
  await expect(dialog(page).getByRole('alert')).toHaveText(
    'Use JPEG, PNG or HEIC files up to 10 MB.',
  )
  expect(newLots()).toEqual([])
})

test('when the answer is lost, trying again shows the same lot', async ({ page }) => {
  await preview(page)
  let lost = false
  await page.route('**/publish', async (route) => {
    if (lost) return route.continue()
    lost = true
    await route.fetch()
    await route.abort()
  })
  await publishButton(page).click()
  await expect(dialog(page).getByRole('alert')).toHaveText(failed)
  const lots = newLots()
  expect(lots).toHaveLength(1)
  await publishButton(page).click()
  await expect(dialog(page)).toContainText(`Lot ${lots[0]}`)
  expect(newLots()).toEqual(lots)
})

test('Escape while it is being published does not hide the answer', async ({ page }) => {
  await preview(page)
  await page.route('**/publish', async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 1000))
    await route.continue()
  })
  await publishButton(page).click()
  await page.keyboard.press('Escape')
  await page.keyboard.press('Escape')
  await expect(dialog(page)).toHaveAccessibleName('Your listing is published')
})
