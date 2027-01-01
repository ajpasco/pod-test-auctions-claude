import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-83, BUG-390: a location is a city and state of up to 60 characters, in a draft, at
// publishing and in an edit before the first bid (REQ-2 AC1 and its table, D-20;
// docs/mockup.html#s-errors). Listings already saved keep theirs.

const MESSAGE = "Enter the item's city and state."
const shots = '../.pod/screenshots/STR-83'
// 60 characters: a city of 56, a comma, a space and a state of 2.
const LONGEST = `${'S'.repeat(56)}, OR`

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

const main = (page: Page) => page.getByRole('main')
const location = (page: Page) => main(page).getByLabel('Location', { exact: true })
const dialog = (page: Page) => page.getByRole('dialog')
const draftLocation = () => sql("SELECT location FROM listings WHERE status = 'draft'")[0]
const bikeLocation = () => sql('SELECT location FROM listings WHERE lot_number = 1312')[0]

/** Opens the Sell form with a whole draft, its one photo ready, located at `place`. */
async function openDraft(page: Page, place: string) {
  await page.goto('/sell')
  await expect(page.getByRole('heading', { name: 'Sell an item', level: 1 })).toBeVisible()
  sql(
    "UPDATE listings SET title = 'Leica M6 Classic', description = '1986 body in black chrome.', " +
      `category = 'Cameras', location = '${place}', starting_price_cents = 242500, ` +
      "length_days = 3, starts_at = NULL WHERE status = 'draft'",
  )
  sql(
    'INSERT INTO listing_photos (listing_id, position, upload_key, checked_at, small_key, ' +
      "medium_key, large_key) SELECT draft.id, 1, 'uploads/test', now(), small_key, medium_key, " +
      'large_key FROM listings draft, listing_photos JOIN listings lot ON lot.id = listing_id ' +
      "WHERE draft.status = 'draft' AND lot.lot_number = 1268",
  )
  await page.reload()
  await expect(location(page)).toHaveValue(place)
}

/** Types `value` into Location and waits for the API's answer to the save. */
async function typeLocation(page: Page, value: string) {
  const saved = page.waitForResponse((response) => response.request().method() === 'PUT')
  await location(page).fill(value)
  return (await saved).status()
}

/** Each width, in light and dark, with a screenshot of each width in light. */
async function checkScreens(page: Page, name: string) {
  for (const [width, label] of [
    [1280, 'desktop'],
    [390, 'phone'],
  ] as const) {
    await page.setViewportSize({ width, height: 900 })
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      await checkScreen(page)
    }
    await page.emulateMedia({ colorScheme: 'light' })
    await location(page).scrollIntoViewIfNeeded()
    await page.screenshot({ path: `${shots}/after-${name}-${label}.png` })
  }
  await page.setViewportSize({ width: 1280, height: 900 })
}

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  await signIn(context, baseURL!, 'theo@example.com')
})

test('"x" in a draft shows the message beside Location and is not saved', async ({ page }) => {
  await openDraft(page, 'Minneapolis, MN')
  expect(await typeLocation(page, 'x')).toBe(422)
  await expect(location(page)).toHaveAccessibleDescription(MESSAGE)
  await expect(location(page)).toHaveAttribute('aria-invalid', 'true')
  await expect(location(page)).toHaveValue('x')
  expect(draftLocation()).toBe('Minneapolis, MN')
  await checkScreens(page, 'sell-location-x')
})

test('a draft saved with "x" before the rule is refused at publishing', async ({ page }) => {
  await openDraft(page, 'x')
  await main(page).getByRole('button', { name: 'Preview' }).click()
  await expect(location(page)).toHaveAccessibleDescription(MESSAGE)
  await expect(dialog(page)).toHaveCount(0)
  expect(sql("SELECT count(*) FROM listings WHERE status = 'draft'")).toEqual(['1'])
})

test('"Salem, OR" is saved and shown on the lot', async ({ page }) => {
  await openDraft(page, 'Minneapolis, MN')
  expect(await typeLocation(page, 'Salem, OR')).toBe(200)
  await expect(location(page)).not.toHaveAttribute('aria-invalid')
  expect(draftLocation()).toBe('Salem, OR')
  await main(page).getByRole('button', { name: 'Preview' }).click()
  await dialog(page).getByRole('button', { name: 'Publish' }).click()
  await expect(dialog(page)).toHaveAccessibleName('Your listing is published')
  const [lot] = sql('SELECT lot_number FROM listings WHERE lot_number > 2000')
  await page.goto(`/lots/${lot}`)
  await expect(page.getByRole('dialog', { name: 'Leica M6 Classic' })).toContainText('Salem, OR')
})

test('an empty location and one of 61 characters are refused, and one of 60 is saved', async ({ page }) => {
  await openDraft(page, 'Minneapolis, MN')
  expect(await typeLocation(page, `${'S'.repeat(57)}, OR`)).toBe(422)
  await expect(location(page)).toHaveAccessibleDescription(MESSAGE)
  expect(draftLocation()).toBe('Minneapolis, MN')
  expect(await typeLocation(page, LONGEST)).toBe(200)
  await expect(location(page)).not.toHaveAttribute('aria-invalid')
  expect(draftLocation()).toBe(LONGEST)
  // An empty field is a gap that a draft keeps, and the preview refuses it.
  expect(await typeLocation(page, '')).toBe(200)
  await main(page).getByRole('button', { name: 'Preview' }).click()
  await expect(location(page)).toHaveAccessibleDescription(MESSAGE)
  await expect(dialog(page)).toHaveCount(0)
})

test('"x" in an edit before the first bid shows the message and saves nothing', async ({ page }) => {
  await page.goto('/my-listings/' + sql('SELECT id FROM listings WHERE lot_number = 1312')[0] + '/edit')
  await expect(page.getByRole('heading', { name: 'Edit listing', level: 1 })).toBeVisible()
  await expect(location(page)).toHaveValue('Boulder, CO')
  await location(page).fill('x')
  const answer = page.waitForResponse((response) => response.request().method() === 'PUT')
  await main(page).getByRole('button', { name: 'Save changes' }).click()
  expect((await answer).status()).toBe(422)
  await expect(location(page)).toHaveAccessibleDescription(MESSAGE)
  await expect(main(page).getByText('Changes saved.')).toHaveCount(0)
  expect(bikeLocation()).toBe('Boulder, CO')
  await checkScreens(page, 'edit-location-x')
})
