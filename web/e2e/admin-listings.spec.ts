import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-48: an admin finds a listing and removes it (docs/mockup.html#a-listings, #a-remove,
// #a-removed, #b-cancelled).

const root = new URL('../../', import.meta.url).pathname
const shots = '../.pod/screenshots/STR-48'
const RADIO = 'Braun T3 pocket radio'
const NO_REASON = 'Give a reason of up to 500 characters.'
const REASON = 'Pièce « fausse » — the label says "1958".'

/** Runs a statement on the tests' own database. */
function runSql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

const main = (page: Page) => page.getByRole('main')
const rows = (page: Page) => main(page).getByRole('listitem')
const radioRow = (page: Page) => rows(page).filter({ hasText: RADIO })
const dialog = (page: Page) => page.getByRole('dialog', { name: 'Remove this listing?' })
const reason = (page: Page) => dialog(page).getByLabel('Reason')

/** Screens are checked at each width, in light and dark. */
async function checkScreens(page: Page, name?: string) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
      if (name && colorScheme === 'light' && width !== 768) {
        await page.screenshot({
          path: `${shots}/${name}-${width === 1280 ? 'desktop' : 'phone'}.png`,
        })
      }
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

async function search(page: Page, text: string) {
  await page.getByLabel('Title or lot number').fill(text)
  await page.getByLabel('Title or lot number').press('Enter')
  await page.waitForLoadState('networkidle')
}

async function askToRemove(page: Page) {
  await page.goto('/admin/listings')
  await page.waitForLoadState('networkidle')
  await search(page, 'braun')
  await radioRow(page).getByRole('button', { name: 'Remove' }).click()
  await expect(dialog(page)).toBeVisible()
}

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
  await signIn(context, baseURL!, 'admin@example.com')
})

test('an admin finds a lot by part of its title or its number, or is told none match', async ({
  page,
}) => {
  await page.goto('/admin/invites')
  const link = page.getByRole('navigation', { name: 'Admin' }).getByRole('link', { name: 'Listings' })
  await link.click()
  await expect(page).toHaveURL('/admin/listings')
  await expect(page).toHaveTitle('Listings · Lotline')
  await expect(page.getByRole('heading', { name: 'Listings', level: 1 })).toBeVisible()
  await expect(link).toHaveAttribute('aria-current', 'page')

  await search(page, 'braun')
  await expect(rows(page)).toHaveCount(1)
  await expect(radioRow(page)).toContainText('Lot 1309 · $290 · 12 bids')
  await expect(radioRow(page)).toContainText('Live')
  await checkScreens(page, 'after-listings')

  await search(page, '1309')
  await expect(rows(page)).toHaveCount(1)
  await expect(radioRow(page)).toBeVisible()

  await search(page, 'nothing like this')
  await expect(rows(page)).toHaveCount(0)
  await expect(main(page)).toContainText('No listings match “nothing like this”.')
})

test('a reason is needed, and what was typed stays', async ({ page }) => {
  await askToRemove(page)
  await expect(dialog(page)).toContainText(
    `${RADIO} has 12 bids. The auction will be cancelled, and the seller and bidders will get an email.`,
  )
  await expect(dialog(page)).toContainText('Leave out names and emails.')
  await dialog(page).getByRole('button', { name: 'Remove listing' }).click()
  await expect(dialog(page).getByText(NO_REASON)).toBeVisible()
  await expect(reason(page)).toHaveAttribute('aria-invalid', 'true')
  await checkScreens(page, 'after-reason-missing')

  const long = 'x'.repeat(501)
  await reason(page).fill(long)
  await dialog(page).getByRole('button', { name: 'Remove listing' }).click()
  await expect(dialog(page).getByText(NO_REASON)).toBeVisible()
  await expect(reason(page)).toHaveValue(long)

  await dialog(page).getByRole('button', { name: 'Keep listing' }).click()
  await expect(dialog(page)).toBeHidden()
  await expect(radioRow(page)).toContainText('Live')
})

test('a removal cancels the lot, which says an admin removed it', async ({ page }) => {
  await askToRemove(page)
  await reason(page).fill(REASON)
  await dialog(page).getByRole('button', { name: 'Remove listing' }).click()
  await expect(dialog(page)).toBeHidden()
  await expect(page.getByRole('status')).toHaveText(
    'Lot 1309 is cancelled and recorded in its public log.',
  )
  await expect(radioRow(page)).toContainText('Cancelled')
  await expect(radioRow(page).getByRole('button', { name: 'Remove' })).toHaveCount(0)
  await checkScreens(page, 'after-removed')

  await page.goto('/lots/1309')
  await expect(page.getByRole('heading', { name: RADIO })).toBeVisible()
  await expect(
    page.getByText('This auction was removed by an admin. No one won, and no payment is due.'),
  ).toBeVisible()
  await expect(page.getByText(/Cancelled · Removed by an admin/)).toBeVisible()
  await expect(page.getByText(REASON)).toHaveCount(0)
  await expect(page.getByRole('button', { name: /bid/i })).toHaveCount(0)
  await checkScreens(page, 'after-lot')

  // Only the admin log has the reason, as typed.
  await page.goto('/admin/log')
  await expect(rows(page).first()).toContainText('Removed lot 1309')
  await expect(rows(page).first()).toContainText(REASON)
})

test('a lot that ended while the dialog was open is refused, and stays as it was', async ({
  page,
}) => {
  await askToRemove(page)
  runSql(
    `UPDATE auctions SET ends_at = now() - interval '1 second' FROM listings
       WHERE listings.id = listing_id AND lot_number = 1309`,
  )
  await reason(page).fill(REASON)
  await dialog(page).getByRole('button', { name: 'Remove listing' }).click()
  await expect(dialog(page).getByText('This auction has ended.')).toBeVisible()
  await expect(reason(page)).toHaveValue(REASON)
})

/** Whether the photo has loaded, rather than an empty box. */
const loaded = (photo: Locator) =>
  expect.poll(() => photo.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0)

test('each row starts with the lot’s photo, and a lot with none still lines up', async ({
  page,
}) => {
  // The Braun's photo was refused after it was published, so it has none to show (BUG-93).
  runSql(
    `UPDATE listing_photos SET small_key = NULL, medium_key = NULL, large_key = NULL
       FROM listings WHERE listings.id = listing_id AND lot_number = 1309`,
  )
  await page.goto('/admin/listings')
  await page.waitForLoadState('networkidle')
  await expect(radioRow(page).getByRole('img')).toHaveCount(0)
  const pictured = rows(page).filter({ hasNotText: RADIO })
  expect(await pictured.count()).toBeGreaterThan(1)
  for (const row of await pictured.all()) {
    const photo = row.getByRole('img')
    const title = await row.getByRole('heading').textContent()
    await expect(photo).toHaveAccessibleName(`Photo of ${title}`)
    await photo.scrollIntoViewIfNeeded()
    await loaded(photo)
  }
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    const bare = (await radioRow(page).getByRole('heading').boundingBox())!
    const other = (await pictured.first().getByRole('heading').boundingBox())!
    // The title starts where the others do, beside an empty photo's place.
    expect(Math.abs(bare.x - other.x)).toBeLessThan(1)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
  await checkScreens(page, 'after-listings-photos')

  // The row keeps its photo once the lot is removed.
  await search(page, 'leica')
  const leica = rows(page).first()
  await leica.getByRole('button', { name: 'Remove' }).click()
  await reason(page).fill(REASON)
  await dialog(page).getByRole('button', { name: 'Remove listing' }).click()
  await expect(dialog(page)).toBeHidden()
  await expect(leica).toContainText('Cancelled')
  await loaded(leica.getByRole('img'))
  await checkScreens(page, 'after-removed-photo')
})
