import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { expect, type Locator, type Page, request, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-81: what the form, the review and the report say (REQ-3 AC5, AC9 and AC12, REQ-18 AC4).
// BUG-189, BUG-188, BUG-187 and BUG-213.
//
// Lot 1308 has 47 bids, a price of $128,500 and Theo leading with a hidden maximum of $129,000.
// Lot 1312, Theo's Masi bicycle, is scheduled with no bids. `openAt100` opens it at $100.

const root = new URL('../../', import.meta.url).pathname
const support = process.env.SUPPORT_EMAIL ?? 'support@example.com'

const lotDialog = (page: Page) => page.getByRole('dialog').first()
const review = (page: Page) => page.getByRole('dialog', { name: 'Review bid' })
const receipt = (page: Page) => page.getByRole('dialog', { name: 'Bid accepted' })
const maximumField = (page: Page) => lotDialog(page).getByRole('textbox', { name: /maximum/i })
const reviewButton = (page: Page) => lotDialog(page).getByRole('button', { name: 'Review bid' })
const confirmButton = (page: Page) => review(page).getByRole('button', { name: 'Confirm bid' })

test.use({ timezoneId: 'America/New_York' })

function python(code: string) {
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code])
}

/** Opens lot 1312 now, with a $100 starting price, as the worker does at its start. */
function openAt100() {
  python(`
import asyncio
from sqlalchemy import select, text
from app.auctions import opening
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        auction_id, listing_id = (await db.execute(
            select(Auction.id, Listing.id).join(Listing, Listing.id == Auction.listing_id)
            .where(Listing.lot_number == 1312)
        )).one()
        await db.execute(text("UPDATE listings SET starting_price_cents = 10000 WHERE id = :id"), {"id": listing_id})
        await db.execute(text(
            "UPDATE auctions SET current_price_cents = 10000, starts_at = now() - interval '1 minute', "
            "ends_at = now() + interval '5 days' WHERE id = :id"), {"id": auction_id})
        await db.commit()
        await opening.open(db, auction_id)
        await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
}

/** A bid through the API, as `email`'s own browser would send it. */
async function apiBid(baseURL: string, email: string, lot: number, cents: number) {
  const token = execFileSync('bin/sample-session', [email], { cwd: root, encoding: 'utf8' }).trim()
  const api = await request.newContext({
    baseURL,
    extraHTTPHeaders: { Cookie: `lotline_session=${token}`, Origin: baseURL },
  })
  const { csrf_token } = await (await api.get('/api/session')).json()
  const { auction_id } = await (await api.get(`/api/lots/${lot}`)).json()
  const answer = await api.post(`/api/auctions/${auction_id}/bids`, {
    headers: { 'X-CSRF-Token': csrf_token },
    data: { maximum_cents: cents, client_token: randomUUID() },
  })
  expect(answer.status(), await answer.text()).toBe(201)
  await api.dispose()
}

async function open(page: Page, lot: number) {
  await page.goto(`/lots/${lot}`)
  await expect(reviewButton(page)).toBeVisible()
}

async function expectAbove(top: Locator, bottom: Locator) {
  const upper = await top.boundingBox()
  const lower = await bottom.boundingBox()
  expect(upper!.y + upper!.height).toBeLessThanOrEqual(lower!.y)
}

async function checkScreens(page: Page) {
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 800 })
    await checkScreen(page)
  }
  await page.setViewportSize({ width: 1280, height: 800 })
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test("a leader at $105 against a $100 rival is warned in the founder's words, by $5", async ({
  page,
  context,
  baseURL,
}) => {
  openAt100()
  await apiBid(baseURL!, 'maximiliana.f@example.com', 1312, 100_00)
  await apiBid(baseURL!, 'priya@example.com', 1312, 105_00)
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, 1312)
  await maximumField(page).fill('$110')
  await reviewButton(page).click()
  const warning = review(page).getByText(/^Raising your maximum may move the price up/)
  await expect(warning).toHaveText('Raising your maximum may move the price up by as much as $5.')
  await expect(review(page)).not.toContainText('holding the price down')
  await expect(review(page)).not.toContainText('Your last maximum')
  await checkScreens(page)
})

test("a leader's amount out of range names the range checked, from a cent above their maximum", async ({
  page,
  context,
  baseURL,
}) => {
  openAt100()
  // Priya's $500 leads Maximiliana's $295 at $300.
  await apiBid(baseURL!, 'maximiliana.f@example.com', 1312, 295_00)
  await apiBid(baseURL!, 'priya@example.com', 1312, 500_00)
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, 1312)
  await maximumField(page).fill('$400')
  await reviewButton(page).click()
  await expect(lotDialog(page)).toContainText('Enter $500.01 to $1,000,000.')
  await expect(lotDialog(page)).not.toContainText('Enter $505 to')
  await expect(review(page)).toHaveCount(0)
  await checkScreens(page)

  // $500.01 is in that range, and the API takes it.
  await maximumField(page).fill('$500.01')
  await reviewButton(page).click()
  await expect(review(page)).toContainText('$500.01')
  await confirmButton(page).click()
  await expect(receipt(page)).toBeVisible()
  await expect(receipt(page)).toContainText("You're winning")
})

test('a bidder who is not leading types nothing, or not an amount: the range from the minimum', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, 1308)
  for (const typed of ['', 'abc']) {
    await maximumField(page).fill(typed)
    await reviewButton(page).click()
    await expect(lotDialog(page).getByText('Enter $129,000 to $1,000,000.', { exact: true })).toBeVisible()
    await expect(review(page)).toHaveCount(0)
  }
})

test('an outbid bidder sees their own maximum above the outbid form', async ({ page, context, baseURL }) => {
  await apiBid(baseURL!, 'priya@example.com', 1308, 131_000_00)
  await apiBid(baseURL!, 'theo@example.com', 1308, 140_000_00)
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, 1308)
  const lot = lotDialog(page)
  await expect(lot.getByRole('status').filter({ hasText: /^You've been outbid$/ })).toBeVisible()
  const own = lot.getByText('Your maximum is $131,000.', { exact: true })
  await expect(own).toBeVisible()
  const field = lot.getByRole('textbox', { name: 'Your maximum', exact: true })
  await expect(field).toHaveValue('$132,000')
  await expectAbove(own, field)
  await checkScreens(page)
})

test("the cap refusal's report leaves out the maximum, which the screen still names", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, 1308)
  await maximumField(page).fill('$131,000')
  await reviewButton(page).click()
  await expect(review(page)).toBeVisible()
  // Priya's own $1,000,000, placed elsewhere, is the highest allowed.
  await apiBid(baseURL!, 'priya@example.com', 1308, 1_000_000_00)
  await confirmButton(page).click()
  const check = review(page)
  await expect(check.getByRole('alert')).toHaveText('Your maximum is already $1,000,000, the highest allowed.')
  await expect(check).toContainText(support)
  const href = (await check.getByRole('link', { name: 'Report a problem' }).getAttribute('href'))!
  const body = decodeURIComponent(href.split('body=')[1] ?? '')
  expect(body).toContain('Lot 1308, 1989 Porsche 911 Turbo.')
  expect(body).toMatch(/: Your maximum is already the highest allowed\.$/)
  expect(body).not.toContain('$1,000,000')
  for (const maximum of ['1,000,000', '1000000', '100000000']) expect(href).not.toContain(maximum)
})

test('a leader not at their maximum, and a bidder who is not leading, see no warning', async ({
  page,
  context,
  baseURL,
  browser,
}) => {
  // Theo's $129,000 leads lot 1308 at $128,500: his maximum is not holding the price.
  await signIn(context, baseURL!, 'theo@example.com')
  await open(page, 1308)
  await maximumField(page).fill('$140,000')
  await reviewButton(page).click()
  await expect(confirmButton(page)).toBeVisible()
  await expect(review(page)).toContainText('$140,000')
  await expect(review(page)).not.toContainText('may move the price up')
  // Nor does Priya, who is not leading lot 1302.
  const other = await browser.newContext({ baseURL })
  await signIn(other, baseURL!, 'priya@example.com')
  const priya = await other.newPage()
  await open(priya, 1302)
  await maximumField(priya).fill('$700')
  await reviewButton(priya).click()
  await expect(confirmButton(priya)).toBeVisible()
  await expect(review(priya)).toContainText('$700')
  await expect(review(priya)).not.toContainText('may move the price up')
  await other.close()
})
