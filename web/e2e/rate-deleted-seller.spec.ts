import { execFileSync } from 'node:child_process'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-83, BUG-254: once a Paid order's seller has deleted their account, the order shows no
// rating form, and a rating sent from a page opened before is refused and saves nothing (REQ-9
// AC1, AC2, REQ-15 AC3; docs/mockup.html#b-paid). Theo has live lots with bids, so he can't delete
// his account: the sample Technics sale, lot 1254, is handed to Ana Weiss, who has nothing else
// to settle, and she deletes hers.

const technics = 'Technics SL-1200 MK2'
const shots = '../.pod/screenshots/STR-83'
const REFUSED = "This seller deleted their account, so they can't be rated."
const PASSWORD = 'sample-password'

test.use({ timezoneId: 'America/New_York' })

/** Runs Python on the tests' own database, and gives what it prints. */
function python(code: string, ...args: string[]) {
  return execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, ...args], {
    encoding: 'utf8',
  }).trim()
}

/** Runs a query on the tests' own database, and gives the first value of its first row. */
function sql(statement: string) {
  return python(
    'import os, psycopg, sys\n' +
      'done = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])\n' +
      'row = done.fetchone() if done.description else None\n' +
      "print(row[0] if row else '')",
    statement,
  )
}

const technicsOrder = () =>
  sql(
    'SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id' +
      ' JOIN listings ON listings.id = listing_id WHERE lot_number = 1254',
  )
const ratingCount = () => Number(sql('SELECT count(*) FROM ratings'))

/** Marks the Technics order Paid. */
function paid() {
  sql("UPDATE orders SET status = 'paid', paid_at = '2026-12-20T00:30Z'")
}

/** Makes Ana Weiss the seller of the paid Technics sale. */
function handToAna() {
  python(`
import asyncio
from sqlalchemy import func, select, update
from app.accounts.passwords import hash_password
from app.db.engine import make_engine, make_sessions
from app.db.models import Auction, Listing, Order, User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        ana = User(
            email="ana.weiss@example.com", display_name="Ana Weiss", email_confirmed_at=func.now(),
            password_hash=hash_password(${JSON.stringify(PASSWORD)}),
        )
        db.add(ana)
        await db.flush()
        listing = await db.scalar(select(Listing.id).where(Listing.lot_number == 1254))
        auction = await db.scalar(select(Auction.id).where(Auction.listing_id == listing))
        await db.execute(update(Listing).where(Listing.id == listing).values(seller_id=ana.id))
        await db.execute(update(Order).where(Order.auction_id == auction).values(seller_id=ana.id))
        await db.commit()
    await engine.dispose()

asyncio.run(main())
`)
}

/** Ana deletes her account, as the Settings page would. */
function anaDeletes() {
  python(`
import asyncio
from sqlalchemy import select
from app.accounts import deletion
from app.db.engine import make_engine, make_sessions
from app.db.models import User
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        ana = await db.scalar(select(User).where(User.email == "ana.weiss@example.com"))
        await deletion.delete_account(db, ana, ${JSON.stringify(PASSWORD)})
    await engine.dispose()

asyncio.run(main())
`)
}

const main = (page: Page) => page.getByRole('main')
const post = (page: Page) => main(page).getByRole('button', { name: 'Post rating' })

async function openOrder(page: Page) {
  await page.goto(`/orders/${technicsOrder()}`)
  await expect(main(page).getByRole('heading', { name: technics, level: 1 })).toBeVisible()
  await expect(main(page)).toContainText('You paid $780 on Dec 19, 7:30 PM EST.')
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
    await page.screenshot({ path: `${shots}/after-${name}-${label}.png`, fullPage: true })
  }
  await page.setViewportSize({ width: 1280, height: 900 })
}

test.beforeEach(async ({ context, baseURL }) => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  paid()
  await signIn(context, baseURL!, 'priya@example.com')
})

test('a Paid order whose seller still has an account offers "Rate Theo Lindqvist"', async ({ page }) => {
  await openOrder(page)
  await expect(main(page).getByRole('group', { name: 'Rate Theo Lindqvist' })).toBeVisible()
  await expect(post(page)).toBeVisible()
})

test("once the seller has deleted their account, the Paid order shows no rating form", async ({ page }) => {
  handToAna()
  anaDeletes()
  await openOrder(page)
  await expect(main(page)).toContainText('Sold by Deleted user')
  await expect(main(page).getByRole('group')).toHaveCount(0)
  await expect(post(page)).toHaveCount(0)
  await expect(main(page)).not.toContainText('Rate ')
  await checkScreens(page, 'paid-deleted-seller')
})

test('a rating sent from a page opened before the deletion is refused, and nothing is saved', async ({
  page,
}) => {
  handToAna()
  await openOrder(page)
  const form = main(page).getByRole('group', { name: 'Rate Ana Weiss' })
  await expect(form).toBeVisible()
  anaDeletes()
  await form.getByRole('radio', { name: '1 star', exact: true }).check()
  const answer = page.waitForResponse((response) => response.url().endsWith('/rating'))
  await post(page).click()
  expect((await answer).status()).toBe(409)
  await expect(main(page)).toContainText(REFUSED)
  await expect(main(page)).not.toContainText('You rated')
  expect(ratingCount()).toBe(0)
})
