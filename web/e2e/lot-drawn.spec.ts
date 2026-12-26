import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { request } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-73: the bid log and the lot dialog as docs/mockup.html draws them (#v-unsold-result,
// #b-cancelled, #v-lot, #b-accepted, #b-verify). BUG-165, BUG-239, BUG-148, BUG-147, BUG-209, BUG-95.
// Lot 1308, the Porsche, is live with four photos. Lot 1249, the lamp, closed with no bids. Lot 1302
// is live with 8 bids, and lot 1312, the bicycle, is scheduled with none.
const porsche = '1989 Porsche 911 Turbo'
const lamp = 'Paper table lamp, 1970s'
const print = 'Signed abstract screen print, 1969'
const bike = '1982 Masi Gran Criterium'
const root = new URL('../../', import.meta.url).pathname
const shots = new URL('../../.pod/screenshots/STR-73/', import.meta.url).pathname

test.use({ timezoneId: 'America/New_York' })
// Headless browsers hide scrollbars unless told not to, and the figures must fit beside one.
test.use({ launchOptions: { ignoreDefaultArgs: ['--hide-scrollbars'] } })

/** Runs Python with the app's code on the tests' own database. */
function python(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

/** Runs `body` with a database session `db`, the app's models and `lot(number)`, its listing. */
function withDatabase(body: string) {
  python(`
import asyncio
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        async def lot(number):
            return await db.scalar(select(Listing).where(Listing.lot_number == number))
${body
  .split('\n')
  .map((line) => `        ${line}`)
  .join('\n')}
    await engine.dispose()

asyncio.run(main())
`)
}

/** An admin removes lot 1302, as Remove listing does. */
function removeAsAdmin() {
  execFileSync('bin/sample-admin', { cwd: root })
  withDatabase(`from app.admin import listings
admin = await db.scalar(select(User.id).where(User.email == 'admin@example.com'))
await listings.remove(db, admin, (await lot(1302)).id, 'Not as described.')`)
}

/** The bicycle's seller cancels it before any bid, as Cancel listing does. */
function cancelAsSeller() {
  withDatabase(`from app.auctions import cancelling
listing = await lot(1312)
await cancelling.cancel_own(db, listing.seller_id, listing.id)`)
}

const lotDialog = (page: Page, title: string) => page.getByRole('dialog', { name: title })
const entries = (where: Locator) => where.getByRole('list', { name: 'Bid log' }).getByRole('listitem')

async function open(page: Page, address: string) {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

async function shoot(page: Page, name: string) {
  const width = page.viewportSize()!.width
  await page.screenshot({ path: `${shots}after-${name}-${width === 1280 ? 'desktop' : width === 390 ? 'phone' : width}.png` })
}

const box = async (where: Locator) => (await where.boundingBox())!

/** Whether two boxes share no pixel. */
const apart = (a: { x: number; y: number; width: number; height: number }, b: typeof a) =>
  a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y

const style = (where: Locator, property: string) =>
  where.evaluate((element, name) => getComputedStyle(element).getPropertyValue(name), property)

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('the unsold lamp’s closed entry says Unsold at its right, at 1280 and 390', async ({ page }) => {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/lots/1249')
    const lot = lotDialog(page, lamp)
    const closed = entries(lot).first()
    await expect(closed).toContainText('Closed · No bids')
    await shoot(page, 'unsold-log')
    const unsold = closed.getByText('Unsold', { exact: true })
    await expect(unsold).toBeVisible()
    // Beside "Closed · No bids", on its line, at the right.
    const what = await box(closed.getByText('Closed · No bids'))
    const end = await box(unsold)
    expect(end.x, `${width}`).toBeGreaterThan(what.x + what.width)
    expect(Math.abs(end.y + end.height / 2 - (what.y + what.height / 2)), `${width}`).toBeLessThanOrEqual(2)
    const entry = await box(closed)
    expect(Math.abs(entry.x + entry.width - (end.x + end.width)), `${width}`).toBeLessThanOrEqual(1)
    // The opened entry keeps its start price there.
    await expect(entries(lot).last()).toContainText('$45 start')
    await checkScreen(page)
  }
})

/** The lot shows no price block: no "Last price", no terms at all, and the message before the log. */
async function expectNoPriceBlock(page: Page, lot: Locator, message: string, name: string) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await expect(lot.getByText(message)).toBeVisible()
    await shoot(page, name)
    await expect(lot).not.toContainText('Last price')
    await expect(lot).not.toContainText('Starting price')
    await expect(lot.getByRole('term')).toHaveCount(0)
    await expect(lot.getByRole('definition')).toHaveCount(0)
    // Under the title and seller come the message, then its log.
    const seller = await box(lot.getByText(/^Sold by/))
    const said = await box(lot.getByText(message))
    const log = await box(lot.getByRole('list', { name: 'Bid log' }))
    expect(said.y, `${width}`).toBeGreaterThanOrEqual(seller.y + seller.height)
    expect(log.y, `${width}`).toBeGreaterThanOrEqual(said.y + said.height)
    await expect(entries(lot).first()).toContainText('Cancelled ·')
    await checkScreen(page)
  }
}

test('lot 1302, removed by an admin, shows the message and then its log, with no price', async ({
  page,
}) => {
  removeAsAdmin()
  await open(page, '/lots/1302')
  const lot = lotDialog(page, print)
  await expect(entries(lot).first()).toContainText('Cancelled · Removed by an admin')
  await expectNoPriceBlock(
    page,
    lot,
    'This auction was removed by an admin. No one won, and no payment is due.',
    'removed',
  )
})

test('a lot its seller cancelled shows no price block either', async ({ page }) => {
  cancelAsSeller()
  await open(page, '/lots/1312')
  const lot = lotDialog(page, bike)
  await expect(entries(lot).first()).toContainText('Cancelled · Seller')
  await expectNoPriceBlock(page, lot, 'This auction was cancelled.', 'cancelled')
})

test('the four photos’ buttons have no border and sit 8 pixels apart, at 1280 and 390', async ({
  page,
}) => {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/lots/1308')
    const lot = lotDialog(page, porsche)
    await expect(lot.getByText('1 of 4', { exact: true })).toBeVisible()
    await shoot(page, 'photo-buttons')
    const buttons = ['Previous photo', 'Next photo', 'Zoom photo'].map((name) =>
      lot.getByRole('button', { name, exact: true }),
    )
    const boxes = []
    for (const button of buttons) {
      // Neither the button nor anything holding it inside the photo draws a border.
      const borders = await button.evaluate((element) => {
        const found = []
        for (let at: Element | null = element; at && at.tagName !== 'DIALOG'; at = at.parentElement) {
          if (at.querySelector('img') && at !== element) break
          const { borderTopWidth, borderRightWidth, borderBottomWidth, borderLeftWidth } = getComputedStyle(at)
          const sides = [borderTopWidth, borderRightWidth, borderBottomWidth, borderLeftWidth]
          if (sides.some((side) => side !== '0px')) found.push(`${at.tagName} ${sides.join(' ')}`)
        }
        return found
      })
      expect(borders, `${width}`).toEqual([])
      boxes.push(await box(button))
    }
    for (const [at, each] of boxes.slice(1).entries()) {
      const before = boxes[at]
      expect(Math.round(each.x - (before.x + before.width)), `${width}: gap ${at + 1}`).toBe(8)
      expect(Math.round(each.y), `${width}: line ${at + 1}`).toBe(Math.round(before.y))
    }
  }
})

test('at 360 by 640, with the bid form open, no photo control overlaps another, Watch or Close', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await page.setViewportSize({ width: 360, height: 640 })
  await open(page, '/lots/1308')
  const lot = lotDialog(page, porsche)
  await expect(lot.getByRole('button', { name: 'Review bid' })).toBeVisible()
  await shoot(page, 'short-photo')
  // The photo is short here, so its controls sit between the heart and Close.
  const photo = await box(lot.getByRole('img', { name: /photo 1 of 4/ }))
  expect(photo.height).toBeLessThan(112)
  const controls = [
    lot.getByRole('button', { name: /^(Watch|Stop watching) / }),
    page.getByRole('button', { name: 'Close', exact: true }),
    lot.getByRole('button', { name: 'Zoom photo', exact: true }),
    lot.getByRole('button', { name: 'Previous photo', exact: true }),
    lot.getByRole('button', { name: 'Next photo', exact: true }),
  ]
  const place = lot.getByText('1 of 4', { exact: true })
  // The place, where it shows, is kept clear of them too.
  if (await place.isVisible()) controls.push(place)
  const boxes = []
  for (const control of controls) {
    await expect(control).toBeVisible()
    const found = await box(control)
    // Inside the photo, so none hides another by sitting outside it.
    expect(found.x).toBeGreaterThanOrEqual(photo.x)
    expect(found.x + found.width).toBeLessThanOrEqual(photo.x + photo.width + 0.5)
    boxes.push({ name: (await control.getAttribute('aria-label')) ?? 'place', ...found })
  }
  const overlaps = []
  for (const [at, a] of boxes.entries()) {
    for (const b of boxes.slice(at + 1)) if (!apart(a, b)) overlaps.push(`${a.name} overlaps ${b.name}`)
  }
  expect(overlaps).toEqual([])
  await checkScreen(page)
})

/** The lot's price and its time left, each the figure under its label. */
const figures = (lot: Locator) => [
  lot.getByRole('definition').filter({ hasText: /^\$[\d,]+$/ }),
  lot.getByRole('definition').filter({ hasText: /^\d+h \d+m \d+s$/ }),
]

/** Gives the dialog's scrolling part a classic scrollbar, which takes room from its content. */
async function classicScrollbar(page: Page) {
  await page.addStyleTag({
    content: 'dialog *::-webkit-scrollbar { width: 17px } dialog *::-webkit-scrollbar-thumb { background: gray }',
  })
  return page.locator('dialog *').evaluateAll((elements) => {
    const scroller = elements.find((element) => getComputedStyle(element).overflowY === 'auto')!
    ;(scroller as HTMLElement).style.overflowY = 'scroll'
    return scroller.clientWidth < (scroller as HTMLElement).offsetWidth
  })
}

test.describe('with a scrollbar style added', () => {
  // The page's own policy refuses an added style, which only this check needs.
  test.use({ bypassCSP: true })

  test('a live lot at 1280 with a classic scrollbar shows both figures at 32 pixels', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 })
    await open(page, '/lots/1308')
    const lot = lotDialog(page, porsche)
    await expect(figures(lot)[1]).toBeVisible()
    expect(await classicScrollbar(page), 'the scrollbar takes room').toBe(true)
    await shoot(page, 'figures-scrollbar')
    for (const figure of figures(lot)) {
      expect(await style(figure, 'font-size')).toBe('32px')
      // The countdown, and the price, on one line.
      const { height } = await box(figure)
      expect(height).toBeLessThan(32 * 1.2 * 1.5)
    }
    await checkScreen(page)
  })
})

test('the same lot at 670, 600 and 390 shows them at 24 pixels, side by side', async ({ page }) => {
  for (const width of [670, 600, 390]) {
    await page.setViewportSize({ width, height: 900 })
    await open(page, '/lots/1308')
    const lot = lotDialog(page, porsche)
    await expect(figures(lot)[1]).toBeVisible()
    if (width !== 670) await shoot(page, 'figures')
    const [price, left] = figures(lot)
    for (const figure of [price, left]) {
      expect(await style(figure, 'font-size'), `${width}`).toBe('24px')
      expect((await box(figure)).height, `${width}: one line`).toBeLessThan(24 * 1.2 * 1.5)
    }
    const [a, b] = [await box(price), await box(left)]
    expect(Math.round(b.y), `${width}: side by side`).toBe(Math.round(a.y))
    expect(b.x, `${width}: side by side`).toBeGreaterThanOrEqual(a.x + a.width)
    await checkScreen(page)
  }
})

/** Whether the text is in the mono token's font, Geist Mono, loaded, with every digit as wide. */
function inGeistMono(where: Locator) {
  return where.evaluate(async (element) => {
    await document.fonts.ready
    const { fontFamily, fontWeight, fontSize } = getComputedStyle(element)
    // A custom property keeps the quotes around each name, and font-family drops some of them.
    const unquoted = (names: string) => names.replaceAll(/['"]/g, '').trim()
    const token = unquoted(getComputedStyle(document.documentElement).getPropertyValue('--mono'))
    const mono = unquoted(getComputedStyle(document.documentElement).getPropertyValue('--font-geist-mono'))
    const family = unquoted(fontFamily)
    const first = family.split(',')[0].trim()
    const loaded = [...document.fonts].some((face) => face.status === 'loaded' && unquoted(face.family) === first)
    const canvas = document.createElement('canvas').getContext('2d')!
    canvas.font = `${fontWeight} ${fontSize} ${fontFamily}`
    const widths = new Set(['0000', '1111', 'ffff', '----'].map((text) => canvas.measureText(text).width))
    return {
      fromToken: mono !== '' && token.startsWith(mono) && family.startsWith(mono),
      loaded,
      even: widths.size === 1,
    }
  })
}

const geistMono = { fromToken: true, loaded: true, even: true }

test('every receipt code is in Geist Mono: in bid logs, a receipt and on Verify a bid', async ({
  page,
  context,
  baseURL,
}) => {
  await page.setViewportSize({ width: 1280, height: 900 })
  // The lamp's log: entry codes.
  await open(page, '/lots/1249')
  const lampLog = entries(lotDialog(page, lamp))
  await expect(lampLog).toHaveCount(2)
  for (const entry of await lampLog.all()) {
    expect(await inGeistMono(entry.getByText(/^[0-9a-f]{12}$/))).toEqual(geistMono)
  }

  // The Porsche's log: bids' receipt codes.
  await open(page, '/lots/1308')
  await lotDialog(page, porsche).getByRole('button', { name: '47 bids' }).click()
  const log = page.getByRole('dialog', { name: 'Bid log' })
  const bidCode = entries(log).first().getByText(/^47-[0-9a-f]{12}$/)
  await expect(bidCode).toBeVisible()
  expect(await inGeistMono(bidCode)).toEqual(geistMono)
  await shoot(page, 'log-codes')

  // A receipt's copy field.
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, '/lots/1308')
  await page.getByRole('textbox', { name: /maximum/ }).fill('131000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('button', { name: 'Confirm bid' }).click()
  const receipt = page.getByRole('dialog', { name: 'Bid accepted' })
  await expect(receipt).toBeVisible()
  expect(await inGeistMono(receipt.getByTestId('receipt-code'))).toEqual(geistMono)
  await shoot(page, 'receipt-code')

  // Verify a bid: the field and the saved receipts.
  await open(page, '/verify')
  const field = page.getByRole('textbox', { name: 'Receipt code' })
  await field.fill('48-7c1e09ab42d9')
  expect(await inGeistMono(field)).toEqual(geistMono)
  const saved = page.getByRole('list', { name: 'Your receipts' }).getByText(/^\d+-[0-9a-f]{12}$/)
  await expect(saved.first()).toBeVisible()
  for (const code of await saved.all()) expect(await inGeistMono(code)).toEqual(geistMono)
  await shoot(page, 'verify')
  await page.setViewportSize({ width: 390, height: 900 })
  await shoot(page, 'verify')
})

/** Priya bids on `lot` through the API, enough to lead it. */
async function bidAsPriya(baseURL: string, lot: number) {
  const token = execFileSync('bin/sample-session', ['priya@example.com'], { cwd: root, encoding: 'utf8' }).trim()
  const api = await request.newContext({
    baseURL,
    extraHTTPHeaders: { Cookie: `lotline_session=${token}`, Origin: baseURL },
  })
  const { csrf_token } = await (await api.get('/api/session')).json()
  const { auction_id, price_cents, increment_cents } = await (await api.get(`/api/lots/${lot}`)).json()
  const answer = await api.post(`/api/auctions/${auction_id}/bids`, {
    headers: { 'X-CSRF-Token': csrf_token },
    data: { maximum_cents: price_cents + 10 * increment_cents, client_token: randomUUID() },
  })
  expect(answer.status(), await answer.text()).toBe(201)
  await api.dispose()
}

test.describe('signed in, with classic scrollbars drawn', () => {
  // The page's own policy refuses an added style, which only this check needs.
  test.use({ bypassCSP: true })

  test('at 360 by 640, with the bid form open, no photo control overlaps', async ({
    page,
    context,
    baseURL,
  }) => {
    // Standing on another lot, Priya's notices sit in the open dialog too, after its scrolling part.
    await bidAsPriya(baseURL!, 1302)
    await signIn(context, baseURL!, 'priya@example.com')
    await page.setViewportSize({ width: 360, height: 640 })
    await open(page, '/lots/1308')
    await expect(page.locator('dialog').getByRole('region', { name: 'Notices' })).toBeAttached()
    await page.addStyleTag({
      content: '*::-webkit-scrollbar { width: 15px } *::-webkit-scrollbar-thumb { background: gray }',
    })
    const lot = lotDialog(page, porsche)
    await expect(lot.getByRole('button', { name: 'Review bid' })).toBeVisible()
    const photo = await box(lot.getByRole('img', { name: /photo 1 of 4/ }))
    expect(photo.height).toBeLessThan(112)
    const controls = [
      lot.getByRole('button', { name: /^(Watch|Stop watching) / }),
      page.getByRole('button', { name: 'Close', exact: true }),
      lot.getByRole('button', { name: 'Zoom photo', exact: true }),
      lot.getByRole('button', { name: 'Previous photo', exact: true }),
      lot.getByRole('button', { name: 'Next photo', exact: true }),
    ]
    const place = lot.getByText('1 of 4', { exact: true })
    // The place, where it shows, is kept clear of them too.
    if (await place.isVisible()) controls.push(place)
    const boxes = []
    for (const control of controls) {
      await expect(control).toBeVisible()
      const found = await box(control)
      const name = (await control.getAttribute('aria-label')) ?? 'place'
      expect(found.x, name).toBeGreaterThanOrEqual(photo.x)
      expect(found.x + found.width, name).toBeLessThanOrEqual(photo.x + photo.width + 0.5)
      expect(found.y, name).toBeGreaterThanOrEqual(photo.y)
      expect(found.y + found.height, name).toBeLessThanOrEqual(photo.y + photo.height + 0.5)
      boxes.push({ name, ...found })
    }
    const overlaps = []
    for (const [at, a] of boxes.entries()) {
      for (const b of boxes.slice(at + 1)) if (!apart(a, b)) overlaps.push(`${a.name} overlaps ${b.name}`)
    }
    expect(overlaps).toEqual([])
    await page.screenshot({ path: `${shots}after-360x640-scrollbar-signed-in.png` })
    await checkScreen(page)
  })
})
