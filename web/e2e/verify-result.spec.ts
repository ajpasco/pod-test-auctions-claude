import { execFileSync } from 'node:child_process'
import { readFile } from 'node:fs/promises'
import { expect, type Page, type Request, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData } from './support/session.ts'

// The sample data's Technics sale (lot 1254): nine bids, Bidder 4 wins at $780 with $790 over the
// runner-up's $770. The paper lamp (lot 1249) closed with no bids.
const technics = 'Technics SL-1200 MK2'
const lamp = 'Paper table lamp, 1970s'
const CHECKS = [
  'Entries are unbroken and in order',
  /maximums? match(es)? (their|its) seals?/i,
  'The rules give the same winner and price',
  'No bids after the end',
  'No bids from the seller',
] as const
const shared = new URL('../../tests/vectors/auctions/', import.meta.url)

test.use({ timezoneId: 'America/New_York' })

/** Runs Python with the app's code on the tests' own database. */
function python(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

/** Cancels lot 1291 as an admin's removal would: the row locked, the status and the entry. */
function cancelLot() {
  python(`
import asyncio
from sqlalchemy import select
from app.auctions.clock import db_now, in_ms
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.log import entries
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        auction = await db.scalar(
            select(Auction).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == 1291).with_for_update()
        )
        auction.status = "cancelled"
        await db.flush()
        now = await db_now(db)
        await entries.add(db, auction.id, "cancelled", {"time": in_ms(now), "reason": "Not as described."})
    await engine.dispose()

asyncio.run(main())
`)
}

async function sharedLog(name: string) {
  return JSON.parse(await readFile(new URL(`${name}.json`, shared), 'utf8')).log
}

/** Answers the page's request for the saved log with one of the shared logs. */
async function serve(page: Page, name: string) {
  const log = await sharedLog(name)
  await page.route('**/api/auctions/*/log/file', (route) => route.fulfill({ json: log }))
}

/**
 * Serves one of the shared logs on the Technics sale, with the lot shown made to agree with it:
 * its lot number, price and winner, as the page compares them with the file (BUG-181). Gives the
 * lot number to open.
 */
async function showAs(page: Page, name: string) {
  const log = await sharedLog(name)
  python(`
import asyncio
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Bid, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine).begin() as db:
        listing = await db.scalar(select(Listing).where(Listing.lot_number == 1254))
        auction = await db.scalar(select(Auction).where(Auction.listing_id == listing.id))
        assert auction.status == ${JSON.stringify(log.status)}
        listing.lot_number = ${Number(log.lot)}
        auction.current_price_cents = ${Number(log.price)}
        auction.leading_bid_id = await db.scalar(
            select(Bid.id).where(Bid.auction_id == auction.id, Bid.bidder_number == ${Number(log.winner)})
            .order_by(Bid.sequence.desc()).limit(1)
        )
    await engine.dispose()

asyncio.run(main())
`)
  await page.route('**/api/auctions/*/log/file', (route) => route.fulfill({ json: log }))
  return log.lot as number
}

async function open(page: Page, lot: number) {
  await page.goto(`/lots/${lot}`)
  await page.waitForLoadState('networkidle')
}

const lotDialog = (page: Page, title: string) => page.getByRole('dialog', { name: title })
const result = (page: Page) => page.getByRole('dialog', { name: /Result verified|Check failed/ })

async function verifyResult(page: Page, title = technics) {
  await lotDialog(page, title).getByRole('button', { name: 'Verify result' }).click()
  await expect(result(page)).toBeVisible()
  return result(page)
}

function check(dialog: ReturnType<typeof result>, name: (typeof CHECKS)[number]) {
  return dialog.getByRole('listitem').filter({ hasText: name })
}

async function expectAllPass(dialog: ReturnType<typeof result>) {
  await expect(dialog.getByRole('list', { name: 'Checks' }).getByRole('listitem')).toHaveCount(5)
  for (const name of CHECKS) await expect(check(dialog, name)).toContainText('Pass')
  await expect(dialog).not.toContainText('Fail')
}

async function checkScreens(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      await checkScreen(page)
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 900 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('Verify result on the Technics sale runs the checks in the browser and passes all five', async ({
  page,
}) => {
  await open(page, 1254)
  // Held back a moment, to see the checks running.
  let release = () => {}
  const held = new Promise<void>((resolve) => (release = resolve))
  await page.route('**/api/auctions/*/log/file', async (route) => {
    await held
    await route.continue()
  })
  await lotDialog(page, technics).getByRole('button', { name: 'Verify result' }).click()

  const checking = page.getByRole('dialog', { name: 'Checking the result' })
  await expect(checking).toBeVisible()
  await expect(checking).toContainText(`${technics} · Lot 1254`)
  await expect(checking.getByRole('status')).toContainText('Running the checks in your browser')
  await checkScreens(page)
  release()

  const dialog = page.getByRole('dialog', { name: 'Result verified' })
  await expect(dialog).toBeVisible()
  await expect(dialog).toContainText(`${technics} · Lot 1254`)
  await expect(dialog).toContainText(/Winner\s*Bidder 4/)
  await expect(dialog).toContainText(/Final price\s*\$780/)
  await expect(dialog).toContainText(/Winning maximum\s*\$790/)
  await expect(dialog).toContainText(/Runner-up’s maximum\s*\$770/)
  await expect(dialog).toContainText(/Increment\s*\$10/)
  await expectAllPass(dialog)
  await expect(check(dialog, CHECKS[1])).toContainText('All 9 maximums match their seals')
  await expect(dialog).toContainText(/Final fingerprint\s*Not published yet\./)
  await expect(dialog.getByRole('button', { name: 'View bid log' })).toBeVisible()
  await expect(dialog.getByRole('button', { name: 'Save log' })).toBeVisible()
  await checkScreens(page)
})

test('the log is fetched once, and no server says pass or fail', async ({ page }) => {
  await open(page, 1254)
  const asked: Request[] = []
  page.on('request', (request) => asked.push(request))
  await verifyResult(page)
  await expect(result(page)).toContainText('Result verified')

  const calls = asked.filter((request) => new URL(request.url()).pathname.startsWith('/api/'))
  expect(calls.map((request) => `${request.method()} ${new URL(request.url()).pathname}`)).toEqual([
    expect.stringMatching(/^GET \/api\/auctions\/\d+\/log\/file$/),
  ])
  // Nothing else asked a server: no page load, server action or other call.
  const asking = asked.filter((request) => ['document', 'fetch', 'xhr'].includes(request.resourceType()))
  expect(asking).toEqual(calls)
  expect(asked.filter((request) => request.method() !== 'GET')).toEqual([])
  const answer = await (await calls[0]!.response())!.text()
  expect(answer).not.toMatch(/pass|fail|verified|"checks?"/i)
})

test('a lot with no bids passes its two checks and says there is no winner or price', async ({ page }) => {
  await open(page, 1249)
  const dialog = await verifyResult(page, lamp)
  await expect(dialog).toHaveAccessibleName('Result verified')
  await expect(dialog).toContainText(`${lamp} · Lot 1249`)
  await expect(dialog).toContainText('No bids, so there is no winner or price.')
  await expect(dialog).not.toContainText('Winner')
  await expect(dialog).not.toContainText('maximum')
  // REQ-10 AC9: an Unsold result shows the two checks a log with no bids can fail.
  const shown = dialog.getByRole('list', { name: 'Checks' }).getByRole('listitem')
  await expect(shown).toHaveCount(2)
  await expect(shown.nth(0)).toContainText(CHECKS[0])
  await expect(shown.nth(1)).toContainText('The rules give no winner')
  for (const place of [0, 1]) await expect(shown.nth(place)).toContainText('Pass')
  await expect(dialog).not.toContainText('Fail')
  await checkScreens(page)
})

test('one bidder only wins at the starting price, with no runner-up row', async ({ page }) => {
  await open(page, await showAs(page, 'one-bidder'))
  const dialog = await verifyResult(page)
  await expect(dialog).toHaveAccessibleName('Result verified')
  await expect(dialog).toContainText(/Winner\s*Bidder 1/)
  await expect(dialog).toContainText(/Final price\s*\$250/)
  await expect(dialog).toContainText(/Winning maximum\s*\$420/)
  await expect(dialog).not.toContainText('Runner-up')
  await expectAllPass(dialog)
})

test('an auction with extensions, ties and a leader’s raise passes every check', async ({ page }) => {
  await open(page, await showAs(page, 'extensions-ties-raise'))
  const dialog = await verifyResult(page)
  await expect(dialog).toHaveAccessibleName('Result verified')
  await expect(dialog).toContainText(/Winner\s*Bidder 2/)
  await expect(dialog).toContainText(/Final price\s*\$300/)
  await expectAllPass(dialog)
})

test('each spoiled log fails the right check in the browser', async ({ page }) => {
  for (const [name, failed] of [
    ['bad-changed', 0],
    ['bad-missing', 0],
    ['bad-swapped', 0],
    ['bad-salt', 1],
    ['bad-price', 2],
    ['bad-late', 3],
    ['bad-seller', 4],
  ] as const) {
    await page.unrouteAll()
    await serve(page, name)
    await open(page, 1254)
    const dialog = await verifyResult(page)
    await expect(dialog, name).toHaveAccessibleName('Check failed')
    await expect(check(dialog, CHECKS[failed]), name).toContainText('Fail')
    for (const [place, other] of CHECKS.entries()) {
      if (place !== failed) await expect(check(dialog, other), `${name}: ${other}`).toContainText('Pass')
    }
  }
})

test('a clean log of another lot is refused', async ({ page }) => {
  await serve(page, 'one-bidder')
  await open(page, 1254)
  const dialog = await verifyResult(page)
  await expect(dialog).toHaveAccessibleName('Check failed')
  await expect(dialog.getByRole('list', { name: 'Checks' }).getByRole('listitem')).toHaveCount(5)
  await expect(check(dialog, CHECKS[0])).toContainText('Fail')
  await expect(check(dialog, CHECKS[2])).toContainText('Fail')
  await expect(dialog).not.toContainText('Bidder 1')
})

test('a sold lot served an empty scheduled file or a cut-off live file is refused', async ({ page }) => {
  for (const [name, failed] of [
    ['scheduled', [0, 1, 2, 3, 4]],
    ['live', [0, 1, 2]],
  ] as const) {
    await page.unrouteAll()
    await page.route('**/api/auctions/*/log/file', async (route) => {
      const log = await (await route.fetch()).json()
      const cut = log.entries.findIndex((each: { kind: string }) => each.kind === 'revealed')
      const served =
        name === 'scheduled'
          ? { ...log, status: 'scheduled', winner: null, price: null, entries: [] }
          : { ...log, status: 'live', winner: null, entries: log.entries.slice(0, cut) }
      await route.fulfill({ json: served })
    })
    await open(page, 1254)
    const dialog = await verifyResult(page)
    await expect(dialog, name).toHaveAccessibleName('Check failed')
    await expect(dialog, name).not.toContainText('No bids, so there is no winner')
    // Every check ran: each one shows Pass or Fail by what it found.
    await expect(dialog.getByRole('list', { name: 'Checks' }).getByRole('listitem')).toHaveCount(5)
    for (const [place, other] of CHECKS.entries()) {
      const shown = (failed as readonly number[]).includes(place) ? 'Fail' : 'Pass'
      await expect(check(dialog, other), `${name}: ${other}`).toContainText(shown)
    }
  }
})

test('the closed bid log shows each revealed maximum and that it matches its seal', async ({
  page,
}) => {
  await open(page, 1254)
  const dialog = await verifyResult(page)
  await dialog.getByRole('button', { name: 'View bid log' }).click()
  const log = page.getByRole('dialog', { name: 'Bid log' })
  await expect(log).toContainText('Lot 1254 · Sold · newest first')
  await expect(log).toContainText(
    'Each bid shows its revealed maximum, whether that matches its seal, and its receipt code.',
  )
  const entries = log.getByRole('list', { name: 'Bid log' }).getByRole('listitem')
  await expect(entries.first()).toContainText(/Closed\s*·\s*Bidder 4 won/)
  await expect(entries.first()).toContainText('$780 price')
  await expect(entries.filter({ hasText: 'Bid 9' })).toContainText(/\$790\s*Matches/)
  await log.getByRole('button', { name: 'Show earlier bids' }).click()
  await expect(entries.filter({ hasText: 'Bid 8' })).toContainText(/\$770\s*Matches/)
  await expect(log).not.toContainText('Sealed')
  await checkScreens(page)
})

test('Save log on a closed lot holds every maximum and salt, and the result', async ({ page }) => {
  await open(page, 1254)
  const dialog = await verifyResult(page)
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    dialog.getByRole('button', { name: 'Save log' }).click(),
  ])
  expect(download.suggestedFilename()).toBe('lotline-1254.json')
  const saved = JSON.parse(await readFile((await download.path())!, 'utf8'))
  expect(saved).toMatchObject({ lot: 1254, status: 'sold', winner: 4, price: 780_00 })
  const revealed = saved.entries.find((entry: { kind: string }) => entry.kind === 'revealed')
  expect(revealed.data.bids).toHaveLength(9)
  for (const each of revealed.data.bids) {
    expect(Object.keys(each).sort()).toEqual(['bid', 'maximum', 'salt'])
    expect(each.salt).toMatch(/^[0-9a-f]{64}$/)
  }
  expect(revealed.data.bids.at(-1).maximum).toBe(790_00)
})

test('a live or cancelled lot has no Verify result, and its maximums stay sealed', async ({ page }) => {
  cancelLot()
  for (const lot of [1308, 1291]) {
    await open(page, lot)
    const dialog = page.getByRole('dialog').first()
    await expect(dialog.getByRole('button', { name: 'Verify result' })).toHaveCount(0)
    const answer = await page.request.get(`/api/auctions/${await auctionOf(page, lot)}/log/file`)
    const text = await answer.text()
    expect(text).not.toMatch(/maximum|salt/i)
    expect(JSON.parse(text).status).toBe(lot === 1308 ? 'live' : 'cancelled')
  }
})

async function auctionOf(page: Page, lot: number) {
  const answer = await page.request.get(`/api/lots/${lot}`)
  return (await answer.json()).auction_id as number
}
