import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { request, type WebSocketRoute } from '@playwright/test'
import { formatPrice } from '../lib/format.ts'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const hasselblad = 'Hasselblad 500C/M'
const porsche = '1989 Porsche 911 Turbo'
const failed = "That didn't go through. Try again."
const empty = 'Nothing saved yet. Select the heart on a lot to watch it.'

const main = (page: Page) => page.getByRole('main')
const cards = (page: Page) => main(page).getByRole('article')
const card = (page: Page, title: string) => cards(page).filter({ has: page.getByRole('heading', { name: title }) })
const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })
const lotDialog = (page: Page, title: string) => page.getByRole('dialog', { name: title })
/** A lot's heart, by the name it has now. */
const watchButton = (within: Locator, title: string) =>
  within.getByRole('button', { name: `Watch ${title}`, exact: true })
const stopButton = (within: Locator, title: string) =>
  within.getByRole('button', { name: `Stop watching ${title}`, exact: true })
const watchCalls = /\/api\/auctions\/\d+\/watch$/

/** Runs a statement on the tests' own database. */
function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' + 'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** How many lots the database holds as watched. */
function watchCount() {
  const code =
    'import os, psycopg\n' +
    'print(psycopg.connect(os.environ["DATABASE_URL"]).execute("SELECT count(*) FROM watches").fetchone()[0])'
  return Number(
    execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code], { encoding: 'utf8' }),
  )
}

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

/** Screens are checked at 1280 and 390 wide, in light and dark. */
async function checkScreens(page: Page) {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 390]) {
      await page.setViewportSize({ width, height: 800 })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 800 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test.describe('signed in', () => {
  test.beforeEach(async ({ context, baseURL }) => {
    await signIn(context, baseURL!, 'priya@example.com')
  })

  test('filter to the Hasselblad, watch it and reload: the heart is on, and it is in Watchlist', async ({ page }) => {
    await open(page, '/?q=hasselblad')
    await expect(cards(page)).toHaveCount(1)
    const heart = watchButton(card(page, hasselblad), hasselblad)
    await expect(heart).toHaveAttribute('aria-pressed', 'false')
    await heart.click()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'true')
    // The lot did not open.
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(page).toHaveURL(/\?q=hasselblad$/)
    await page.waitForLoadState('networkidle')

    await page.reload()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'true')

    await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Watchlist' }).click()
    await expect(page).toHaveURL(/\/watchlist$/)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Watchlist')
    await expect(cards(page)).toHaveCount(1)
    await expect(stopButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'true')
    await checkScreens(page)
  })

  test('watching a lot on its card changes the banner too, and the lot does not open', async ({ page }) => {
    await open(page, '/')
    await expect(banner(page).getByRole('heading')).toHaveText(porsche)
    await watchButton(card(page, porsche), porsche).click()
    await expect(stopButton(card(page, porsche), porsche)).toBeVisible()
    await expect(stopButton(banner(page), porsche)).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await expect(page).toHaveURL(/\/$/)
    await checkScreens(page)

    // And from the banner back again.
    await stopButton(banner(page), porsche).click()
    await expect(watchButton(card(page, porsche), porsche)).toHaveAttribute('aria-pressed', 'false')
    await expect(watchButton(banner(page), porsche)).toHaveAttribute('aria-pressed', 'false')
    await expect(page.getByRole('dialog')).toHaveCount(0)
    await page.waitForLoadState('networkidle')
    await page.reload()
    await expect(watchButton(card(page, porsche), porsche)).toHaveAttribute('aria-pressed', 'false')
  })

  test('the heart on the lot watches it, and the card behind it shows so', async ({ page }) => {
    await open(page, '/?q=hasselblad')
    await card(page, hasselblad).getByRole('link').click()
    const dialog = lotDialog(page, hasselblad)
    await expect(dialog).toBeVisible()
    await watchButton(dialog, hasselblad).click()
    await expect(stopButton(dialog, hasselblad)).toHaveAttribute('aria-pressed', 'true')
    await dialog.getByRole('button', { name: 'Close' }).click()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'true')

    // At its own address after a reload too.
    await page.waitForLoadState('networkidle')
    await open(page, '/lots/1306')
    await expect(stopButton(lotDialog(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'true')
    await checkScreens(page)
  })

  test('on a phone the heart and the close button sit level, inside the photo', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 800 })
    await open(page, '/lots/1306')
    const dialog = lotDialog(page, hasselblad)
    const heart = (await watchButton(dialog, hasselblad).boundingBox())!
    const close = (await dialog.getByRole('button', { name: 'Close' }).boundingBox())!
    const photo = (await dialog.getByRole('img', { name: hasselblad }).boundingBox())!
    expect(Math.abs(heart.y - close.y)).toBeLessThanOrEqual(1)
    for (const button of [heart, close]) {
      expect(button.y).toBeGreaterThanOrEqual(photo.y)
      expect(button.x).toBeGreaterThanOrEqual(photo.x)
      expect(button.x + button.width).toBeLessThanOrEqual(photo.x + photo.width)
      expect(button.y + button.height).toBeLessThanOrEqual(photo.y + photo.height)
    }
    // They do not overlap.
    expect(heart.x + heart.width).toBeLessThan(close.x)
  })

  test('unwatching from Watchlist takes it off, and an empty list says so', async ({ page }) => {
    await open(page, '/')
    await watchButton(card(page, porsche), porsche).click()
    await watchButton(card(page, hasselblad), hasselblad).click()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toBeVisible()
    await page.waitForLoadState('networkidle')

    await open(page, '/watchlist')
    await expect(cards(page)).toHaveCount(2)
    await stopButton(card(page, porsche), porsche).click()
    await expect(cards(page)).toHaveCount(1)
    await expect(card(page, hasselblad)).toBeVisible()
    await page.waitForLoadState('networkidle')
    await page.reload()
    await expect(cards(page)).toHaveCount(1)

    await stopButton(card(page, hasselblad), hasselblad).click()
    await expect(cards(page)).toHaveCount(0)
    await expect(main(page)).toContainText(empty)
    await page.waitForLoadState('networkidle')
    await page.reload()
    await expect(main(page)).toContainText(empty)
    const link = main(page).getByRole('link', { name: 'See live auctions' })
    await expect(link).toHaveAttribute('href', '/')
    await checkScreens(page)
    await link.click()
    await expect(page).toHaveURL(/\/$/)
  })

  test('when the call fails, the heart goes back and the shared message shows', async ({ page }) => {
    await open(page, '/?q=hasselblad')
    await page.route(watchCalls, (route) => route.abort())
    await watchButton(card(page, hasselblad), hasselblad).click()
    await expect(card(page, hasselblad).getByRole('alert')).toContainText(failed)
    await expect(watchButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'false')
    await page.unroute(watchCalls)
    expect(watchCount()).toBe(0)
    // It works again once the API answers.
    await watchButton(card(page, hasselblad), hasselblad).click()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toBeVisible()
    await expect(card(page, hasselblad).getByRole('alert')).toHaveCount(0)
  })

  test('on a phone the failure message stays on the screen, even on the left card', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 800 })
    await open(page, '/')
    await page.route(watchCalls, (route) => route.abort())
    const left = cards(page).first()
    await left.getByRole('button', { name: /^Watch / }).click()
    const message = left.getByRole('alert')
    await expect(message).toContainText(failed)
    const box = (await message.boundingBox())!
    const photo = (await left.boundingBox())!
    expect(box.x).toBeGreaterThanOrEqual(0)
    expect(box.x + box.width).toBeLessThanOrEqual(390)
    // It stays inside its card.
    expect(box.x).toBeGreaterThanOrEqual(photo.x)
    expect(box.x + box.width).toBeLessThanOrEqual(photo.x + photo.width)
  })

  test('on a phone the failure message covers neither a card\'s time nor the banner\'s arrows', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 800 })
    await open(page, '/')
    await page.route(watchCalls, (route) => route.abort())
    /** Whether two boxes share any area. */
    const overlap = (a: { x: number; y: number; width: number; height: number }, b: typeof a) =>
      a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height

    for (const at of [0, 1]) {
      const one = cards(page).nth(at)
      await one.getByRole('button', { name: /^Watch / }).click()
      const message = one.getByRole('alert')
      await expect(message).toContainText(failed)
      // The pill around the card's time left.
      const time = (await one.locator('time').locator('..').boundingBox())!
      const box = (await message.boundingBox())!
      expect(overlap(box, time)).toBe(false)
      expect(box.x).toBeGreaterThanOrEqual(0)
      expect(box.x + box.width).toBeLessThanOrEqual(390)
    }

    await banner(page).getByRole('button', { name: /^Watch / }).click()
    const message = banner(page).getByRole('alert')
    await expect(message).toContainText(failed)
    const box = (await message.boundingBox())!
    expect(box.x).toBeGreaterThanOrEqual(0)
    expect(box.x + box.width).toBeLessThanOrEqual(390)
    for (const name of ['Previous featured auction', 'Next featured auction']) {
      const arrow = (await banner(page).getByRole('button', { name }).boundingBox())!
      expect(overlap(box, arrow)).toBe(false)
    }
    expect(watchCount()).toBe(0)
  })

  test('at 390, 768 and 1280 wide, with a 65-character title, the failure message is whole and covers nothing', async ({
    page,
  }) => {
    const long = '1989 Porsche 911 Turbo coupe in Guards Red with its book and keys'
    expect(long).toHaveLength(65)
    sql(`UPDATE listings SET title = '${long}' WHERE lot_number = 1308`)
    type Box = { x: number; y: number; width: number; height: number }
    const overlap = (a: Box, b: Box) =>
      a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height
    /** Whether the message lies wholly inside the screen and inside every box that would cut it off. */
    const whole = (message: Locator) =>
      message.evaluate((element) => {
        const box = element.getBoundingClientRect()
        const inside = (outer: DOMRect) =>
          box.left >= outer.left - 0.5 &&
          box.right <= outer.right + 0.5 &&
          box.top >= outer.top - 0.5 &&
          box.bottom <= outer.bottom + 0.5
        if (box.width === 0 || box.height === 0) return false
        if (box.left < 0 || box.right > document.documentElement.clientWidth) return false
        for (let at = element.parentElement; at; at = at.parentElement) {
          const { overflowX, overflowY } = getComputedStyle(at)
          if ((overflowX !== 'visible' || overflowY !== 'visible') && !inside(at.getBoundingClientRect())) return false
        }
        return true
      })
    const failedMessage = async (within: Locator) => {
      const message = within.getByRole('alert')
      await expect(message).toContainText(failed)
      expect(await whole(message)).toBe(true)
      return (await message.boundingBox())!
    }

    for (const size of [
      { width: 390, height: 800 },
      { width: 768, height: 800 },
      { width: 1280, height: 800 },
      // A short phone screen, where the lot's photo gives up height.
      { width: 390, height: 600 },
    ]) {
      await page.setViewportSize(size)
      await open(page, '/')
      await page.route(watchCalls, (route) => route.abort())

      await expect(banner(page).getByRole('heading', { name: long })).toBeVisible()
      await watchButton(banner(page), long).click()
      const box = await failedMessage(banner(page))
      for (const name of ['Previous featured auction', 'Next featured auction']) {
        const arrow = (await banner(page).getByRole('button', { name }).boundingBox())!
        expect(overlap(box, arrow)).toBe(false)
      }

      for (const one of [card(page, long), cards(page).first(), cards(page).nth(1)]) {
        await one.getByRole('button', { name: /^Watch / }).click()
        const box = await failedMessage(one)
        const time = (await one.locator('time').locator('..').boundingBox())!
        expect(overlap(box, time)).toBe(false)
      }

      await card(page, long).getByRole('link').click()
      const dialog = lotDialog(page, long)
      await watchButton(dialog, long).click()
      const inLot = await failedMessage(dialog)
      expect(overlap(inLot, (await dialog.getByRole('button', { name: 'Close' }).boundingBox())!)).toBe(false)
      await page.unroute(watchCalls)
    }
    expect(watchCount()).toBe(0)
  })

  test('a heart changed before a change of account does not show to the next account', async ({
    page,
    context,
  }) => {
    await open(page, '/')
    await watchButton(card(page, hasselblad), hasselblad).click()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toBeVisible()
    await page.waitForLoadState('networkidle')
    expect(watchCount()).toBe(1)

    // Priya's session ends elsewhere, as signing out in another tab does; this page is not reloaded.
    await context.clearCookies()

    // Theo signs in on this page without a full load: Watchlist sends a visitor to sign in.
    await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Watchlist' }).click()
    await expect(page).toHaveURL(/\/sign-in$/)
    await page.getByLabel('Email').fill('theo@example.com')
    await page.getByLabel('Password').fill('sample-password')
    await page.getByRole('button', { name: 'Sign in' }).click()
    await expect(page).toHaveURL(/\/$/)
    await expect(page.getByRole('link', { name: 'Sign in' })).toHaveCount(0)

    // Theo's hearts follow Theo's own watchlist, and Theo's own changes go through.
    await expect(watchButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'false')
    await expect(watchButton(banner(page), porsche)).toHaveAttribute('aria-pressed', 'false')
    await watchButton(card(page, porsche), porsche).click()
    await expect(stopButton(card(page, porsche), porsche)).toBeVisible()
    await page.waitForLoadState('networkidle')
    await expect(page.getByRole('main').getByRole('alert')).toHaveCount(0)
    expect(watchCount()).toBe(2)
    await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Watchlist' }).click()
    await expect(page).toHaveURL(/\/watchlist$/)
    await expect(cards(page)).toHaveCount(1)
    await expect(card(page, porsche)).toBeVisible()
  })

  test('two quick selections end as the last one asked', async ({ page }) => {
    await open(page, '/?q=hasselblad')
    // Slow answers, so the second selection comes before the first is answered.
    await page.route(watchCalls, async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 400))
      await route.continue()
    })
    const heart = card(page, hasselblad).getByRole('button', {
      name: hasselblad,
    })
    await heart.click()
    await heart.click()
    await expect(heart).toHaveAttribute('aria-pressed', 'false')
    await page.waitForTimeout(1200)
    await expect(heart).toHaveAttribute('aria-pressed', 'false')
    expect(watchCount()).toBe(0)

    await heart.click()
    await heart.click()
    await heart.click()
    await expect(heart).toHaveAttribute('aria-pressed', 'true')
    await page.waitForTimeout(1600)
    await expect(heart).toHaveAttribute('aria-pressed', 'true')
    expect(watchCount()).toBe(1)
    await page.unroute(watchCalls)
    await page.reload()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'true')
  })

  test('a watched lot that closed or was cancelled stays listed, with its status', async ({ page }) => {
    await open(page, '/')
    await watchButton(card(page, porsche), porsche).click()
    await watchButton(card(page, hasselblad), hasselblad).click()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toBeVisible()
    await page.waitForLoadState('networkidle')
    sql("UPDATE auctions SET status = 'cancelled' WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1306)")
    sql(
      "UPDATE auctions SET status = 'sold', ends_at = now() - interval '1 minute' " +
        'WHERE listing_id = (SELECT id FROM listings WHERE lot_number = 1308)',
    )
    await open(page, '/watchlist')
    await expect(cards(page)).toHaveCount(2)
    await expect(card(page, hasselblad)).toContainText('Cancelled')
    await expect(card(page, porsche)).toContainText('Sold')
    await checkScreens(page)
  })

  test('another account sees its own watchlist, not this one', async ({ page, context, baseURL }) => {
    await open(page, '/?q=hasselblad')
    await watchButton(card(page, hasselblad), hasselblad).click()
    await expect(stopButton(card(page, hasselblad), hasselblad)).toBeVisible()
    await page.waitForLoadState('networkidle')

    await context.clearCookies()
    await signIn(context, baseURL!, 'theo@example.com')
    await open(page, '/watchlist')
    await expect(main(page)).toContainText(empty)
    await open(page, '/?q=hasselblad')
    await expect(watchButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'false')
  })

  test('the heart works from the keyboard, and its name says what it does and to which lot', async ({ page }) => {
    await open(page, '/?q=hasselblad')
    const heart = card(page, hasselblad).getByRole('button')
    await heart.focus()
    await expect(heart).toHaveAccessibleName(`Watch ${hasselblad}`)
    await page.keyboard.press('Enter')
    await expect(heart).toHaveAccessibleName(`Stop watching ${hasselblad}`)
    await expect(heart).toHaveAttribute('aria-pressed', 'true')
    await expect(heart).toBeFocused()
    await page.keyboard.press('Space')
    await expect(heart).toHaveAccessibleName(`Watch ${hasselblad}`)
    await expect(heart).toHaveAttribute('aria-pressed', 'false')
    await expect(page.getByRole('dialog')).toHaveCount(0)
    // Tab moves from the card's link to its heart.
    await card(page, hasselblad).getByRole('link').focus()
    await page.keyboard.press('Tab')
    await expect(heart).toBeFocused()
  })
})

test('a page drawn for a visitor sends no heart for an account signed in elsewhere, and keeps none', async ({
  page,
  context,
  baseURL,
}) => {
  // Tab 1 is drawn for a visitor.
  await open(page, '/')
  await page.evaluate(() => Object.assign(window, { notReloaded: true }))

  // Priya signs in in tab 2.
  await signIn(context, baseURL!, 'priya@example.com')
  const other = await context.newPage()
  await open(other, '/')
  await expect(other.getByRole('link', { name: 'Sign in' })).toHaveCount(0)

  // In tab 1 she selects the Hasselblad's heart: the page is out of date, and nothing is sent.
  await watchButton(card(page, hasselblad), hasselblad).click()
  await expect(card(page, hasselblad).getByRole('alert')).toContainText(failed)
  await expect(watchButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'false')
  await page.waitForLoadState('networkidle')
  expect(watchCount()).toBe(0)

  // She signs out in tab 2, and someone else searches in tab 1 without a reload.
  await context.clearCookies()
  await other.close()
  const search = page.getByRole('banner').getByRole('searchbox')
  await search.fill('hasselblad')
  await search.press('Enter')
  await expect(page).toHaveURL(/\?q=hasselblad$/)
  await expect(cards(page)).toHaveCount(1)
  expect(await page.evaluate(() => 'notReloaded' in window)).toBe(true)
  await expect(watchButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'false')
  expect(watchCount()).toBe(0)
})

test('a visitor who selects a heart is asked to sign in, and nothing is saved', async ({ page }) => {
  await open(page, '/')
  await watchButton(card(page, hasselblad), hasselblad).click()
  const ask = page.getByRole('dialog', { name: 'Sign in to watch' })
  await expect(ask).toBeVisible()
  await expect(ask).toContainText('Sign in to bid or watch. Lotline is invite-only.')
  await expect(watchButton(card(page, hasselblad), hasselblad)).toHaveAttribute('aria-pressed', 'false')
  await checkScreens(page)
  expect(watchCount()).toBe(0)
  await ask.getByRole('link', { name: 'Sign in' }).click()
  await expect(page).toHaveURL(/\/sign-in$/)

  // The banner's and the lot's hearts ask too.
  await open(page, '/')
  await watchButton(banner(page), porsche).click()
  await expect(page.getByRole('dialog', { name: 'Sign in to watch' })).toBeVisible()
  await page.keyboard.press('Escape')
  await open(page, '/lots/1306')
  await watchButton(lotDialog(page, hasselblad), hasselblad).click()
  await expect(page.getByRole('dialog', { name: 'Sign in to watch' })).toBeVisible()
  expect(watchCount()).toBe(0)

  // Watchlist itself asks for sign-in.
  await open(page, '/watchlist')
  await expect(page).toHaveURL(/\/sign-in$/)
})

/**
 * Adds `count` live copies of the Leica, lots 9001 up, listed by `seller` just now. Each ends a
 * second before the one numbered below it, and all before every sample lot, so the copies come
 * first when the soonest ending lead.
 */
function addCopies(seller: string, count: number) {
  pythonCode(`
import asyncio
from datetime import timedelta
from sqlalchemy import func, select
from app.auctions import scheduling
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, ListingPhoto, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    async with sessions() as db:
        seller = await db.scalar(select(User.id).where(User.email == ${JSON.stringify(seller)}))
        photo = await db.scalar(
            select(ListingPhoto).join(Listing, Listing.id == ListingPhoto.listing_id)
            .where(Listing.lot_number == 1268).order_by(ListingPhoto.position).limit(1)
        )
        soonest = await db.scalar(select(func.min(Auction.ends_at)).where(Auction.status == "live"))
        for n in range(1, ${count} + 1):
            listing = Listing(
                seller_id=seller, lot_number=9000 + n, title=f"Leica copy {n}", description="A copy.",
                category="Cameras", location="Boulder, CO", starting_price_cents=100_00, length_days=3,
                status="published", published_at=func.now(),
            )
            db.add(listing)
            await db.flush()
            db.add(ListingPhoto(
                listing_id=listing.id, position=1, upload_key=f"uploads/copy-{n}", checked_at=func.now(),
                small_key=photo.small_key, medium_key=photo.medium_key, large_key=photo.large_key,
            ))
            auction = await scheduling.schedule(db, listing)
            auction.ends_at = soonest - timedelta(seconds=n)
            await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
}

function pythonCode(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

// STR-63: Watchlist follows its lots live, 24 a page (REQ-21 AC2, REQ-5 AC2).
test.describe('24 a page, followed live', () => {
  const root = new URL('../../', import.meta.url).pathname
  // Tries come at growing waits, so a return can take a few seconds.
  const back = { timeout: 15_000 }

  /** The sample's live lots, ending soonest first, as Watchlist orders them. */
  function soonest(count: number): number[] {
    const code =
      'import os, psycopg, sys\n' +
      'rows = psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
      '"SELECT lot_number FROM listings JOIN auctions ON auctions.listing_id = listings.id ' +
      "WHERE auctions.status = 'live' ORDER BY ends_at, auctions.id LIMIT %s\", (int(sys.argv[1]),)).fetchall()\n" +
      'print(" ".join(str(row[0]) for row in rows))'
    const out = execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, String(count)], {
      encoding: 'utf8',
    })
    return out.trim().split(' ').map(Number)
  }



  /** Priya watches these lots. */
  function watchAll(lots: number[]) {
    sql(
      `INSERT INTO watches (user_id, auction_id)
       SELECT users.id, auctions.id FROM users, auctions JOIN listings ON listings.id = auctions.listing_id
       WHERE users.email = 'priya@example.com' AND lot_number IN (${lots.join(', ')})`,
    )
  }

  /** A bid through the API, as `email`'s own browser would send it. Returns the lot as it is now. */
  async function bid(baseURL: string, email: string, lot: number, dollars: number) {
    const token = execFileSync('bin/sample-session', [email], { cwd: root, encoding: 'utf8' }).trim()
    const api = await request.newContext({
      baseURL,
      extraHTTPHeaders: { Cookie: `lotline_session=${token}`, Origin: baseURL },
    })
    const { csrf_token } = await (await api.get('/api/session')).json()
    const { auction_id } = await (await api.get(`/api/lots/${lot}`)).json()
    const answer = await api.post(`/api/auctions/${auction_id}/bids`, {
      headers: { 'X-CSRF-Token': csrf_token },
      data: { maximum_cents: dollars * 100, client_token: randomUUID() },
    })
    expect(answer.status(), await answer.text()).toBe(201)
    const now: { price_cents: number; bid_count: number; title: string } = await (
      await api.get(`/api/lots/${lot}`)
    ).json()
    await api.dispose()
    return now
  }

  const bids = (count: number) => `${count} ${count === 1 ? 'bid' : 'bids'}`
  const pager = (page: Page) => main(page).getByRole('navigation', { name: 'Pages' })

  /** The page's live connection, through a switch that can cut it and let it back. */
  async function cuttable(page: Page) {
    let cut = false
    const open: WebSocketRoute[] = []
    await page.routeWebSocket(/\/ws$/, (socket) => {
      if (cut) {
        void socket.close()
        return
      }
      const server = socket.connectToServer()
      socket.onMessage((message) => server.send(message))
      server.onMessage((message) => socket.send(message))
      open.push(socket)
    })
    return {
      async cut() {
        cut = true
        for (const socket of open.splice(0)) await socket.close()
      },
      restore() {
        cut = false
      },
    }
  }

  test.beforeEach(async ({ context, baseURL }) => {
    await signIn(context, baseURL!, 'priya@example.com')
  })

  test('30 watched lots: 24 on the first page and 6 on the next, with previous and next', async ({ page }) => {
    addCopies('theo@example.com', 24)
    const lots = soonest(30)
    watchAll(lots)
    await open(page, '/watchlist')
    await expect(cards(page)).toHaveCount(24)
    await expect(pager(page)).toContainText('Page 1 of 2')
    await expect(pager(page).getByRole('button', { name: 'Previous' })).toBeDisabled()
    await pager(page).getByRole('link', { name: 'Next' }).click()
    await expect(page).toHaveURL(/\/watchlist\?page=2$/)
    await expect(cards(page)).toHaveCount(6)
    await expect(pager(page)).toContainText('Page 2 of 2')
    await expect(pager(page).getByRole('button', { name: 'Next' })).toBeDisabled()
    await pager(page).getByRole('link', { name: 'Previous' }).click()
    await expect(page).toHaveURL(/\/watchlist(\?page=1)?$/)
    await expect(cards(page)).toHaveCount(24)
  })

  test('a bid on a lot on the second page changes its price and bid count within a second', async ({
    page,
    baseURL,
  }) => {
    addCopies('theo@example.com', 24)
    const lots = soonest(30)
    watchAll(lots)
    const frames: string[] = []
    page.on('websocket', (socket) => socket.on('framereceived', ({ payload }) => frames.push(String(payload))))
    await open(page, '/watchlist?page=2')
    await expect(cards(page)).toHaveCount(6)
    // The Leica, a sample lot, ends after the 24 copies and two more.
    const lot = lots[27]!
    await expect.poll(() => frames.some((frame) => JSON.parse(frame).lot_number === lot)).toBe(true)
    // The second page follows its own six lots, and none of the first page's.
    expect(frames.some((frame) => JSON.parse(frame).lot_number === lots[0])).toBe(false)

    const now = await bid(baseURL!, 'garage@example.com', lot, 1_000_000)
    const shown = card(page, now.title)
    await expect(shown).toContainText(formatPrice(now.price_cents), { timeout: 1000 })
    await expect(shown).toContainText(bids(now.bid_count), { timeout: 1000 })
  })

  test('the connection drops: prices are marked as last known, then caught up', async ({ page, baseURL }) => {
    const lots = soonest(3)
    watchAll(lots)
    const live = await cuttable(page)
    await open(page, '/watchlist')
    await expect(cards(page)).toHaveCount(3)
    await expect(main(page).getByText(/Last known/)).toHaveCount(0)

    await live.cut()
    await expect(main(page).getByRole('status').filter({ hasText: /^Reconnecting$/ })).toBeVisible()
    await expect(cards(page).filter({ hasText: 'Last known' })).toHaveCount(3)
    const now = await bid(baseURL!, 'garage@example.com', lots[0]!, 1_000_000)
    live.restore()

    await expect(card(page, now.title)).toContainText(formatPrice(now.price_cents), back)
    await expect(card(page, now.title)).toContainText(bids(now.bid_count))
    await expect(main(page).getByText(/Last known/)).toHaveCount(0)
    await expect(main(page).getByRole('status').filter({ hasText: /^Reconnecting$/ })).toHaveCount(0)
  })

  test('unwatching the only lot on the second page leaves the pager, not the empty state', async ({ page }) => {
    addCopies('theo@example.com', 24)
    watchAll(soonest(25))
    await open(page, '/watchlist?page=2')
    await expect(cards(page)).toHaveCount(1)
    const title = (await cards(page).getByRole('heading').textContent())!
    await stopButton(card(page, title), title).click()
    await expect(cards(page)).toHaveCount(0)
    await expect(main(page)).not.toContainText(empty)
    await expect(pager(page)).toContainText('Page 2 of 2')
    await pager(page).getByRole('link', { name: 'Previous' }).click()
    await expect(cards(page)).toHaveCount(24)
  })

  test('a page past the last goes to the last page, never the empty state', async ({ page }) => {
    addCopies('theo@example.com', 24)
    watchAll(soonest(30))
    await open(page, '/watchlist?page=3')
    await expect(page).toHaveURL(/\/watchlist\?page=2$/)
    await expect(cards(page)).toHaveCount(6)
    await expect(pager(page)).toContainText('Page 2 of 2')
    await expect(main(page)).not.toContainText(empty)
  })

})
