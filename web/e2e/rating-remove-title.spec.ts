import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-85, BUG-331: on a profile, the Remove this rating? dialog's title is the dialog's 32 pixel
// bold title (docs/mockup.html#a-rating-remove), not the profile's 14 pixel grey caption. The
// profile's own captions, Listings included, keep their style (REQ-11 AC1).

const root = new URL('../../', import.meta.url).pathname
const INSULT = 'Comment containing a personal insult.'

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** Sells Theo's lot 1309 to Owen, paid, and Owen rates Theo 2 stars with a comment. */
function owenRatesTheo() {
  sql(
    `INSERT INTO users (email, display_name, email_confirmed_at)
     VALUES ('owen@example.com', 'Owen Castellano', now())`,
  )
  sql(
    `WITH sold AS (UPDATE auctions SET status = 'sold', current_price_cents = 78000, bid_count = 9
       FROM listings WHERE listings.id = listing_id AND lot_number = 1309
       RETURNING auctions.id, listings.seller_id),
     sale AS (INSERT INTO orders (auction_id, buyer_id, seller_id, final_price_cents, fee_cents,
         seller_amount_cents, status, pay_by_at, paid_at)
       SELECT sold.id, (SELECT id FROM users WHERE email = 'owen@example.com'), seller_id, 78000,
         3900, 74100, 'paid', timestamptz '2026-12-11T17:00Z', timestamptz '2026-12-10T17:00Z'
       FROM sold RETURNING id, buyer_id, seller_id)
     INSERT INTO ratings (order_id, rater_id, rated_id, stars, comment, created_at)
       SELECT id, buyer_id, seller_id, 2, '${INSULT}', timestamptz '2026-12-10T17:00Z' FROM sale`,
  )
}

const main = (page: Page) => page.getByRole('main')
const dialog = (page: Page) => page.getByRole('dialog', { name: 'Remove this rating?' })

async function openTheo(page: Page) {
  await page.goto('/lots/1268')
  await page.getByRole('dialog').getByRole('link', { name: 'Theo Lindqvist' }).click()
  await page.waitForURL(/\/profiles\/\d+$/)
  await expect(main(page).getByRole('heading', { name: 'Theo Lindqvist' })).toBeVisible()
}

/** A text's size, weight and colour, with the colour as the browser writes it. */
const styleOf = (text: Locator) =>
  text.evaluate((element) => {
    const style = getComputedStyle(element)
    return { size: style.fontSize, weight: style.fontWeight, color: style.color }
  })

/** A colour token of the page, as the browser writes it in a computed style. */
const token = (page: Page, name: string) =>
  page.evaluate((name) => {
    const probe = document.createElement('span')
    probe.style.color = `var(${name})`
    document.body.append(probe)
    const color = getComputedStyle(probe).color
    probe.remove()
    return color
  }, name)

test.use({ timezoneId: 'America/New_York' })

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
  owenRatesTheo()
})

for (const width of [1280, 390]) {
  test(`at ${width}, Remove this rating? has the dialog's 32 pixel bold title`, async ({ page, context, baseURL }) => {
    await page.setViewportSize({ width, height: 800 })
    await signIn(context, baseURL!, 'admin@example.com')
    await openTheo(page)
    // Remove opens the dialog once the profile has come to life.
    await expect(async () => {
      await main(page)
        .getByRole('list', { name: 'Ratings' })
        .getByRole('listitem')
        .filter({ hasText: INSULT })
        .getByRole('button', { name: 'Remove' })
        .click()
      await expect(dialog(page)).toBeVisible({ timeout: 1000 })
    }).toPass()
    const title = dialog(page).getByRole('heading', { name: 'Remove this rating?' })
    await expect(title).toBeVisible()
    // Every dialog's title: 32 pixels, the page's bold heading weight (650) and the text colour.
    expect(await styleOf(title)).toEqual({ size: '32px', weight: '650', color: await token(page, '--text') })
    // Not pushed down by the caption's 32 pixel margin.
    expect(await title.evaluate((element) => getComputedStyle(element).marginTop)).toBe('0px')
  })
}

test("the profile's own captions and its Listings heading stay 14 pixels and grey", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await openTheo(page)
  const caption = { size: '14px', weight: '600', color: await token(page, '--muted') }
  await expect(main(page).getByRole('heading', { name: 'Latest comments' })).toBeVisible()
  expect(await styleOf(main(page).getByRole('heading', { name: 'Latest comments' }))).toEqual(caption)
  expect(await styleOf(main(page).getByRole('heading', { name: 'Listings' }))).toEqual(caption)
})
