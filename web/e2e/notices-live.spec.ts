import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { type Browser, expect, type Page, request, test, type WebSocketRoute } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-71: notices light the bell at once (REQ-23 AC9). Lot 1308 is at $128,500 with a hidden
// leader at $129,000. Priya's $131,000 leads, and Theo's $140,000 then passes her.
const porsche = '1989 Porsche 911 Turbo'
const root = new URL('../../', import.meta.url).pathname
const api = new URL('../../api/', import.meta.url).pathname
const shots = new URL('../../.pod/screenshots/STR-71/', import.meta.url).pathname
const PRIYA = 'priya@example.com'
const THEO = 'theo@example.com'

test.use({ timezoneId: 'America/New_York' })

/** Runs Python with the API's own code, in the tests' database. */
function python(code: string, ...args: string[]) {
  return execFileSync('uv', ['run', '--quiet', 'python', '-c', code, ...args], {
    cwd: api,
    encoding: 'utf8',
  })
}

/** A bid through the API, as `email`'s own browser would send it. */
async function bid(baseURL: string, email: string, lot: number, dollars: number) {
  const token = execFileSync('bin/sample-session', [email], { cwd: root, encoding: 'utf8' }).trim()
  const client = await request.newContext({
    baseURL,
    extraHTTPHeaders: { Cookie: `lotline_session=${token}`, Origin: baseURL },
  })
  const { csrf_token } = await (await client.get('/api/session')).json()
  const { auction_id } = await (await client.get(`/api/lots/${lot}`)).json()
  const answer = await client.post(`/api/auctions/${auction_id}/bids`, {
    headers: { 'X-CSRF-Token': csrf_token },
    data: { maximum_cents: dollars * 100, client_token: randomUUID() },
  })
  expect(answer.status(), await answer.text()).toBe(201)
  await client.dispose()
}

/** Ends the lot now and closes it, as the worker's closer would. */
function closeNow(lot: number) {
  python(
    `
import asyncio, sys
from sqlalchemy import text
from app.auctions import closing
from app.db.engine import make_engine, make_sessions
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    sessions = make_sessions(engine)
    async with sessions() as db:
        await db.execute(text(
            "UPDATE auctions SET ends_at = clock_timestamp() - interval '1 second'"
            " WHERE listing_id = (SELECT id FROM listings WHERE lot_number = :lot)"
        ), {"lot": int(sys.argv[1])})
        await db.commit()
    await closing.close_due(sessions)
    await engine.dispose()

asyncio.run(main())
`,
    String(lot),
  )
}

/** Asks for a confirmation email to `email`, as the app's own code does. */
function confirmationFor(email: string) {
  python(
    `
import asyncio, sys
from sqlalchemy import select
from app.db.engine import make_engine, make_sessions
from app.db.models import User
from app.notify import queue
from app.settings import get_settings

async def main():
    engine = make_engine(get_settings().database_url.get_secret_value())
    async with make_sessions(engine)() as db:
        user_id = await db.scalar(select(User.id).where(User.email == sys.argv[1]))
        await queue.add(db, "confirm_email", 900_001, user_id=user_id)
        await db.commit()
    await engine.dispose()

asyncio.run(main())
`,
    email,
  )
}

async function pageOf(browser: Browser, baseURL: string, email: string | null) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  if (email) await signIn(context, baseURL, email)
  return context.newPage()
}

/** Every frame the page's live connections hear, from now on. */
function frames(page: Page) {
  const heard: string[] = []
  page.on('websocket', (socket) => {
    socket.on('framereceived', ({ payload }) => heard.push(String(payload)))
  })
  return heard
}

const signs = (heard: string[]) => heard.filter((frame) => !('lot_number' in JSON.parse(frame)))

/** Waits until the page's connection has said where it stands on the lot, so it is listening. */
async function standing(heard: string[], lot: number, where: string) {
  await expect
    .poll(() =>
      heard.some((frame) => {
        const message = JSON.parse(frame)
        return message.lot_number === lot && message.standing === where
      }),
    )
    .toBe(true)
}

/** How many times the page has asked for its notices. */
function listReads(page: Page) {
  const reads = { count: 0 }
  page.on('request', (sent) => {
    if (new URL(sent.url()).pathname === '/api/notices' && sent.method() === 'GET') reads.count += 1
  })
  return reads
}

const bell = (page: Page) => page.getByRole('banner').getByRole('button', { name: /^Notifications/ })
const dot = (page: Page) => bell(page).locator('[data-dot]')
const outbidNotice = (page: Page) =>
  page
    .getByRole('region', { name: 'Notices' })
    .getByRole('listitem')
    .filter({ hasText: `You've been outbid on the ${porsche}.` })

async function settle(page: Page, path: string) {
  await page.goto(path)
  await page.waitForLoadState('networkidle')
  await expect(bell(page)).toBeVisible()
}

/** Opens and closes the panel, which marks every notice so far as seen. */
async function seeAll(page: Page) {
  await bell(page).click()
  await expect(page.getByRole('dialog', { name: 'Notifications' })).toBeVisible()
  await bell(page).click()
  await expect(dot(page)).toHaveCount(0)
}

/** Starts each account with no notices, so that only what the test does can light the dot. */
function forget(...emails: string[]) {
  python(
    `
import os, sys, psycopg
with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
    for email in sys.argv[1:]:
        db.execute(
            "DELETE FROM notifications WHERE user_id = (SELECT id FROM users WHERE email = %s)",
            (email,),
        )
`,
    ...emails,
  )
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  forget(PRIYA, THEO)
})

test('outbid while on other pages: the red dot within a second on each, and the outbid notice as before', async ({
  browser,
  baseURL,
}) => {
  mkdirSync(shots, { recursive: true })
  await bid(baseURL!, PRIYA, 1308, 131_000)
  const one = await pageOf(browser, baseURL!, PRIYA)
  const heard = frames(one)
  const other = await one.context().newPage()
  const heardOther = frames(other)
  await settle(one, '/settings')
  await settle(other, '/')
  await standing(heard, 1308, 'leading')
  await standing(heardOther, 1308, 'leading')
  for (const page of [one, other]) await expect(bell(page)).toHaveAccessibleName('Notifications')
  for (const width of [1280, 390]) {
    await one.setViewportSize({ width, height: 800 })
    await one.screenshot({ path: `${shots}before-${width}.png` })
  }

  await bid(baseURL!, THEO, 1308, 140_000)
  for (const page of [one, other]) {
    await expect(dot(page)).toBeVisible({ timeout: 1000 })
    await expect(bell(page)).toHaveAccessibleName('Notifications, new')
  }
  expect(signs(heard).map((frame) => JSON.parse(frame))).toEqual([{ notices: true }])
  // REQ-5 AC5's on-screen notice is unchanged.
  await expect(outbidNotice(one)).toBeVisible()
  for (const width of [1280, 390]) {
    await one.setViewportSize({ width, height: 800 })
    await expect(dot(one)).toBeVisible()
    await checkScreen(one)
    await one.screenshot({ path: `${shots}after-${width}.png` })
  }
})

test('the winner and the loser each see the red dot within a second of the close', async ({
  browser,
  baseURL,
}) => {
  await bid(baseURL!, PRIYA, 1308, 131_000)
  await bid(baseURL!, THEO, 1308, 140_000)
  const priya = await pageOf(browser, baseURL!, PRIYA)
  const theo = await pageOf(browser, baseURL!, THEO)
  const heardPriya = frames(priya)
  const heardTheo = frames(theo)
  // Priya's outbid notice is seen first, so that only the close can light her dot.
  await settle(priya, '/settings')
  await seeAll(priya)
  await settle(theo, '/settings')
  await seeAll(theo)
  await standing(heardPriya, 1308, 'outbid')
  await standing(heardTheo, 1308, 'leading')

  closeNow(1308)
  for (const page of [priya, theo]) await expect(dot(page)).toBeVisible({ timeout: 1000 })
})

test('a confirmation email row loads the list again, and the dot stays off', async ({ browser, baseURL }) => {
  const page = await pageOf(browser, baseURL!, PRIYA)
  const heard = frames(page)
  const reads = listReads(page)
  await settle(page, '/settings')
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  await expect.poll(() => heard.length + reads.count).toBeGreaterThan(0)
  const before = reads.count

  confirmationFor(PRIYA)
  await expect.poll(() => reads.count, { timeout: 1000 }).toBeGreaterThan(before)
  await page.waitForTimeout(300)
  await expect(dot(page)).toHaveCount(0)
  await expect(bell(page)).toHaveAccessibleName('Notifications')
})

test('the bidder who passes her and a visitor hear nothing of it', async ({ browser, baseURL }) => {
  await bid(baseURL!, PRIYA, 1308, 131_000)
  const priya = await pageOf(browser, baseURL!, PRIYA)
  const heardPriya = frames(priya)
  const theo = await pageOf(browser, baseURL!, THEO)
  const heardTheo = frames(theo)
  const visitor = await pageOf(browser, baseURL!, null)
  const heardVisitor = frames(visitor)
  await settle(priya, '/settings')
  await expect(bell(priya)).toHaveAccessibleName('Notifications')
  await settle(theo, '/')
  await seeAll(theo)
  await visitor.goto('/lots/1308')
  await visitor.waitForLoadState('networkidle')
  await standing(heardPriya, 1308, 'leading')
  await expect.poll(() => heardVisitor.length).toBeGreaterThan(0)

  await bid(baseURL!, THEO, 1308, 140_000)
  await expect(dot(priya)).toBeVisible({ timeout: 1000 })
  await priya.waitForTimeout(500)
  expect(signs(heardTheo)).toEqual([])
  expect(signs(heardVisitor)).toEqual([])
  await expect(dot(theo)).toHaveCount(0)
  await expect(bell(visitor)).toHaveCount(0)
})

test('when the connection drops and returns, the list is loaded again', async ({ browser, baseURL }) => {
  const page = await pageOf(browser, baseURL!, PRIYA)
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
  const reads = listReads(page)
  await settle(page, '/settings')
  await expect(bell(page)).toHaveAccessibleName('Notifications')
  await expect.poll(() => open.length).toBeGreaterThan(0)
  await expect.poll(() => reads.count).toBeGreaterThan(0)

  cut = true
  for (const socket of open.splice(0)) await socket.close()
  await page.waitForTimeout(300)
  const whileDown = reads.count
  cut = false
  await expect.poll(() => open.length, { timeout: 15_000 }).toBeGreaterThan(0)
  await expect.poll(() => reads.count, { timeout: 5_000 }).toBeGreaterThan(whileDown)
})
