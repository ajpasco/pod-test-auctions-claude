import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, type Request, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-36: Verify a bid by its receipt (REQ-10 AC6, AC8, AC10). The sample data's Technics sale (lot
// 1254) has nine bids. Bidder 4, Priya, won at $780 with bids 6 and 9; bid 8 is Ines's, Bidder 3.
// Lot 1308, the Porsche, is live with 47 bids. Lot 1291, the Eames chair, is live with 26.
const technics = 'Technics SL-1200 MK2'
const porsche = '1989 Porsche 911 Turbo'
const root = new URL('../../', import.meta.url).pathname
const unknown = 'No receipt matches that code. Check it and try again.'
const shots = new URL('../../.pod/screenshots/STR-36/', import.meta.url).pathname

test.use({ timezoneId: 'America/New_York' })

/** Runs Python with the app's code on the tests' own database, and gives what it prints. */
function python(code: string) {
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code], {
    encoding: 'utf8',
  }).trim()
}

/** The receipt code of bid `bid` on lot `lot`, from the database. */
function codeOf(lot: number, bid: number) {
  return python(`
import asyncio
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Bid, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        print(await db.scalar(
            select(Bid.receipt_code).join(Auction, Auction.id == Bid.auction_id)
            .join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == ${lot}, Bid.sequence == ${bid})
        ))
    await engine.dispose()

asyncio.run(main())
`)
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

const field = (page: Page) => page.getByRole('textbox', { name: 'Receipt code' })
const found = (page: Page) => page.getByRole('dialog', { name: 'Receipt found' })
const checks = (dialog: Locator) => dialog.getByRole('list', { name: 'Checks' }).getByRole('listitem')

async function openVerify(page: Page, address = '/verify') {
  await page.goto(address)
  await page.waitForLoadState('networkidle')
}

/** Enters a code on Verify a bid and checks it. */
async function enter(page: Page, code: string) {
  await field(page).fill(code)
  await page.getByRole('button', { name: 'Check receipt' }).click()
}

async function checkScreens(page: Page, name?: string) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 900 })
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme })
      await checkScreen(page)
      if (name && colorScheme === 'light') {
        await page.screenshot({ path: `${shots}after-${name}-${width === 1280 ? 'desktop' : 'phone'}.png` })
      }
    }
  }
  await page.emulateMedia({ colorScheme: 'light' })
  await page.setViewportSize({ width: 1280, height: 900 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('anyone opens Verify a bid from the menu and sees the receipt code field', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Verify a bid' }).click()
  await expect(page).toHaveURL(/\/verify$/)
  await expect(page.getByRole('heading', { name: 'Verify a bid' })).toBeVisible()
  await expect(field(page)).toBeVisible()
  await expect(page.getByText('A number, a hyphen and 12 characters.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Your receipts' })).toHaveCount(0)
  await checkScreens(page, 'verify')
})

test('bid, then Check receipt: bid number, time, fingerprint pass and time to close', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await page.goto('/lots/1308')
  await page.waitForLoadState('networkidle')
  await page.getByRole('textbox', { name: /maximum/ }).fill('131000')
  await page.getByRole('button', { name: 'Review bid' }).click()
  await page.getByRole('button', { name: 'Confirm bid' }).click()
  const receipt = page.getByRole('dialog', { name: 'Bid accepted' })
  await expect(receipt).toBeVisible()
  const code = (await receipt.getByTestId('receipt-code').textContent())!.trim()

  await receipt.getByRole('link', { name: 'Check receipt' }).click()

  const dialog = found(page)
  await expect(dialog).toBeVisible()
  await expect(page).toHaveURL(new RegExp(`/verify\\?code=${code}$`))
  await expect(dialog).toContainText(`${porsche} · Lot 1308`)
  await expect(dialog).toContainText(/Bid\s*48/)
  await expect(dialog).toContainText(/Recorded\s*\w{3} \d+, \d+:\d\d (AM|PM)/)
  await expect(dialog).toContainText(/Your maximum\s*\$131,000/)
  await expect(dialog).toContainText(/Other maximums\s*Sealed/)
  await expect(dialog).toContainText(/Time to close\s*\d/)
  await expect(checks(dialog)).toHaveCount(1)
  await expect(checks(dialog).filter({ hasText: 'Fingerprint matches the log' })).toContainText('Pass')
  await expect(dialog.getByTestId('receipt-code')).toHaveText(code)
  await expect(dialog).not.toContainText('This bid')
  await expect(dialog.getByRole('button', { name: 'View bid log' })).toBeVisible()
  await expect(dialog.getByRole('button', { name: 'Save log' })).toBeVisible()
  await checkScreens(page, 'live-receipt')
})

test('a Technics code: two passes, and the entry marked in its log', async ({ page }) => {
  const code = codeOf(1254, 9)
  await openVerify(page)
  await enter(page, code)

  const dialog = found(page)
  await expect(dialog).toBeVisible()
  await expect(dialog).toContainText(`${technics} · Lot 1254 · Sold`)
  await expect(checks(dialog)).toHaveCount(2)
  await expect(checks(dialog).filter({ hasText: 'Fingerprint matches the log' })).toContainText('Pass')
  await expect(checks(dialog).filter({ hasText: 'Maximum matches its seal' })).toContainText('Pass')
  const place = dialog.getByRole('list', { name: 'Its place in the bid log' })
  const marked = place.getByRole('listitem').filter({ hasText: 'This receipt' })
  await expect(marked).toHaveCount(1)
  await expect(marked).toContainText(/Bid 9\s*·\s*Bidder 4/)
  await expect(marked).toContainText('$790')
  await expect(marked).toContainText(code)
  await expect(dialog.getByRole('button', { name: 'View bid log' })).toBeVisible()
  await expect(dialog.getByRole('button', { name: 'Verify result' })).toBeVisible()
  await checkScreens(page, 'closed-receipt')
})

test('the winning code and a losing code say whether that bid won', async ({ page }) => {
  await openVerify(page)
  await enter(page, codeOf(1254, 9))
  await expect(found(page)).toContainText('This bid won at $780.')
  await found(page).getByRole('button', { name: 'Close' }).click()

  await enter(page, codeOf(1254, 8))
  await expect(found(page)).toContainText('This bid did not win. Bidder 4 won at $780.')
  await expect(found(page)).not.toContainText('This bid won')
})

test('a live code says neither sentence: no one has won', async ({ page }) => {
  await openVerify(page)
  await enter(page, codeOf(1308, 12))
  await expect(found(page)).toBeVisible()
  await expect(found(page)).toContainText(/Bid\s*12/)
  await expect(found(page)).not.toContainText(/This bid|won at/)
})

test('an unknown code stays in the field with its message, and an empty one asks for a code', async ({
  page,
}) => {
  await openVerify(page)
  await enter(page, '48-7c1e09ab42d9')
  await expect(page.getByText(unknown)).toBeVisible()
  await expect(field(page)).toHaveValue('48-7c1e09ab42d9')
  await expect(field(page)).toHaveAttribute('aria-invalid', 'true')
  await expect(found(page)).toHaveCount(0)
  await checkScreens(page, 'unknown-code')

  await enter(page, '   ')
  await expect(page.getByText('Enter a receipt code.')).toBeVisible()
  await expect(page.getByText(unknown)).toHaveCount(0)
})

test('a code with spaces around it or capital letters is found', async ({ page }) => {
  const code = codeOf(1254, 3)
  await openVerify(page)
  await enter(page, `  ${code.toUpperCase()}  `)
  await expect(found(page)).toBeVisible()
  await expect(found(page).getByTestId('receipt-code')).toHaveText(code)
})

test('a visitor enters another bidder’s live code: found, and its maximum stays sealed', async ({
  page,
}) => {
  const asked: Request[] = []
  page.on('request', (request) => asked.push(request))
  await openVerify(page)
  await enter(page, codeOf(1308, 47))
  const dialog = found(page)
  await expect(dialog).toBeVisible()
  await expect(dialog).toContainText(/Bid\s*47/)
  await expect(dialog).toContainText(/Maximum\s*Sealed/)
  await expect(dialog).not.toContainText('Your maximum')
  await expect(dialog).not.toContainText('$129,000')
  await expect(checks(dialog).filter({ hasText: 'Fingerprint matches the log' })).toContainText('Pass')
  for (const request of asked) {
    const answer = await request.response()
    if (answer && new URL(request.url()).pathname.startsWith('/api/')) {
      // No revealed maximum or salt, and the receipt's own maximum is empty.
      expect(await answer.text()).not.toMatch(/"maximum"|"salt"|"maximum_cents":\s*\d/)
    }
  }
})

test('Priya picks a saved receipt; an account with no bids has no list', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openVerify(page)
  const list = page.getByRole('list', { name: 'Your receipts' })
  await expect(list.getByRole('listitem')).toHaveCount(2)
  await expect(list.getByRole('listitem').first()).toContainText(technics)
  await expect(list.getByRole('listitem').first()).toContainText(codeOf(1254, 9))
  await expect(list.getByRole('listitem').last()).toContainText(codeOf(1254, 6))
  await checkScreens(page, 'saved-receipts')
  await list.getByRole('listitem').first().getByRole('button', { name: /Check/ }).click()
  await expect(found(page)).toContainText('This bid won at $780.')

  await context.clearCookies()
  // The sample admin has no bids. The sample data alone does not make the account.
  execFileSync('bin/sample-admin', { cwd: root })
  await signIn(context, baseURL!, 'admin@example.com')
  await openVerify(page)
  await expect(field(page)).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Your receipts' })).toHaveCount(0)
  await expect(page.getByRole('list', { name: 'Your receipts' })).toHaveCount(0)
})

test('a cancelled auction’s code is found: the fingerprint passes and the maximum stays sealed', async ({
  page,
}) => {
  const code = codeOf(1291, 1)
  cancelLot()
  await openVerify(page)
  await enter(page, code)
  const dialog = found(page)
  await expect(dialog).toBeVisible()
  await expect(dialog).toContainText(/Cancelled/)
  await expect(checks(dialog)).toHaveCount(1)
  await expect(checks(dialog).filter({ hasText: 'Fingerprint matches the log' })).toContainText('Pass')
  await expect(dialog).toContainText(/Maximum\s*Sealed/)
  await expect(dialog).not.toContainText(/This bid|won at|Time to close/)
})

test('a receipt whose log entry was tampered with shows the failed check', async ({ page }) => {
  const code = codeOf(1254, 6)
  execFileSync('bin/tamper', ['1254', 'maximum', '6', '460'], { cwd: root })
  await openVerify(page)
  await enter(page, code)
  const dialog = found(page)
  await expect(checks(dialog).filter({ hasText: 'Fingerprint matches the log' })).toContainText('Pass')
  await expect(checks(dialog).filter({ hasText: 'Maximum matches its seal' })).toContainText('Fail')
  await checkScreens(page, 'tampered-receipt')

  // A removed entry before it breaks the chain to it.
  const later = codeOf(1254, 7)
  execFileSync('bin/tamper', ['1254', 'remove', '5'], { cwd: root })
  await found(page).getByRole('button', { name: 'Close' }).click()
  await enter(page, later)
  await expect(checks(found(page)).filter({ hasText: 'Fingerprint matches the log' })).toContainText('Fail')
})

test('View bid log after Verify result shows the file that was checked, without asking again', async ({
  page,
}) => {
  await page.goto('/lots/1254')
  await page.waitForLoadState('networkidle')
  await page.getByRole('dialog', { name: technics }).getByRole('button', { name: 'Verify result' }).click()
  const result = page.getByRole('dialog', { name: 'Result verified' })
  await expect(result).toBeVisible()
  const asked: string[] = []
  page.on('request', (request) => asked.push(new URL(request.url()).pathname))

  await result.getByRole('button', { name: 'View bid log' }).click()

  const log = page.getByRole('dialog', { name: 'Bid log' }).getByRole('list', { name: 'Bid log' })
  await expect(log.getByRole('listitem')).toHaveCount(4)
  await expect(log.getByRole('listitem').first()).toContainText('Closed')
  await page.getByRole('dialog', { name: 'Bid log' }).getByRole('button', { name: 'Show earlier bids' }).click()
  await expect(log.getByRole('listitem')).toHaveCount(8)
  expect(asked.filter((path) => path.startsWith('/api/'))).toEqual([])
})
