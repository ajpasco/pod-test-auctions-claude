import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { type Browser, expect, type Page, request, test, type WebSocketRoute } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-31. Lot 1308 is at $128,500 with 47 bids and a hidden leader at $129,000. Priya, the rival,
// bids $131,000, which makes it $129,500 with 48 bids. Theo, a sample bidder, watches the lot.
const porsche = '1989 Porsche 911 Turbo'
const root = new URL('../../', import.meta.url).pathname
// Tries come at growing waits, so a return can take a few seconds.
const back = { timeout: 15_000 }

test.use({ timezoneId: 'America/New_York' })

function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** A bid through the API, as `email`'s own browser would send it. */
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
  await api.dispose()
}

async function theosPage(browser: Browser, baseURL: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  await signIn(context, baseURL, 'theo@example.com')
  return context.newPage()
}

/**
 * Puts the page's live connection through a switch. `cut` ends every open connection and refuses
 * new ones until `restore`. Every connection's frames are kept, newest connection last.
 */
async function cuttable(page: Page) {
  let cut = false
  const open: WebSocketRoute[] = []
  const connections: { sent: string[]; heard: string[] }[] = []
  await page.routeWebSocket(/\/ws$/, (socket) => {
    if (cut) {
      void socket.close()
      return
    }
    const frames = { sent: [] as string[], heard: [] as string[] }
    connections.push(frames)
    const server = socket.connectToServer()
    socket.onMessage((message) => {
      frames.sent.push(String(message))
      server.send(message)
    })
    server.onMessage((message) => {
      frames.heard.push(String(message))
      socket.send(message)
    })
    open.push(socket)
  })
  return {
    connections,
    /** Waits until the newest connection has had the lot's state. */
    async hears(lot: number) {
      await expect
        .poll(
          () => connections.at(-1)?.heard.some((frame) => JSON.parse(frame).lot_number === lot) ?? false,
          back,
        )
        .toBe(true)
    },
    async cut() {
      cut = true
      for (const socket of open.splice(0)) await socket.close()
    },
    restore() {
      cut = false
    },
  }
}

const lotDialog = (page: Page) => page.getByRole('dialog', { name: porsche })
const reconnecting = (page: Page) =>
  lotDialog(page).getByRole('status').filter({ hasText: /^Reconnecting$/ })
const reviewButton = (page: Page) => lotDialog(page).getByRole('button', { name: 'Review bid' })
const field = (page: Page) => lotDialog(page).getByRole('textbox', { name: /maximum/ })

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('cut the connection with a lot open: Reconnecting, the last known price and end, no bidding', async ({
  browser,
  baseURL,
}) => {
  const page = await theosPage(browser, baseURL!)
  const live = await cuttable(page)
  await page.goto('/lots/1308')
  await live.hears(1308)
  const lot = lotDialog(page)
  const end = await lot.locator('time').first().getAttribute('datetime')
  await expect(reviewButton(page)).toBeEnabled()

  await live.cut()
  await expect(reconnecting(page)).toBeVisible()
  await expect(lot.getByText('Live when last seen')).toBeVisible()
  await expect(lot.getByText('Last known bid')).toBeVisible()
  await expect(lot).toContainText('$128,500')
  await expect(lot.getByText('Last known end')).toBeVisible()
  await expect(lot.locator(`time[datetime="${end}"]`).first()).toBeVisible()
  await expect(lot.getByText('You can bid again once we’re back.')).toBeVisible()
  await expect(reviewButton(page)).toBeDisabled()
  // Enter in the field places nothing either.
  await field(page).press('Enter')
  await expect(page.getByRole('dialog', { name: 'Review bid' })).toHaveCount(0)
})

test('a rival bids during the cut: on return the new price shows, and bidding works', async ({
  browser,
  baseURL,
}) => {
  const page = await theosPage(browser, baseURL!)
  const live = await cuttable(page)
  await page.goto('/lots/1308')
  await live.hears(1308)
  const lot = lotDialog(page)
  await expect(lot).toContainText('47 bids')

  await live.cut()
  await expect(reconnecting(page)).toBeVisible()
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  await page.waitForTimeout(500)
  await expect(lot).toContainText('$128,500')
  live.restore()

  await expect(lot).toContainText('$129,500', back)
  await expect(lot).toContainText('48 bids')
  await expect(reconnecting(page)).toHaveCount(0)
  await expect(lot.getByText('Last known bid')).toHaveCount(0)
  await expect(lot.getByText('Current bid')).toBeVisible()
  // Still the same page: nothing reloaded it.
  expect(await page.evaluate(() => performance.getEntriesByType('navigation').length)).toBe(1)
  // The new connection proved who it is with a new ticket.
  const tickets = live.connections.map((each) => JSON.parse(each.sent[0]!).ticket)
  expect(tickets.length).toBeGreaterThanOrEqual(2)
  expect(tickets.at(-1)).toBeTruthy()
  expect(tickets.at(-1)).not.toBe(tickets[0])

  await field(page).fill('$135,000')
  await reviewButton(page).click()
  await page.getByRole('dialog', { name: 'Review bid' }).getByRole('button', { name: 'Confirm bid' }).click()
  await expect(page.getByRole('dialog', { name: 'Bid accepted' })).toBeVisible()
})

test('a late bid extends the end during the cut: on return the lot shows the new end', async ({
  browser,
  baseURL,
}) => {
  // Under two minutes left, so a bid moves the end.
  sql(
    `UPDATE auctions SET ends_at = now() + interval '90 seconds'
     FROM listings WHERE listings.id = auctions.listing_id AND lot_number = 1308`,
  )
  const page = await theosPage(browser, baseURL!)
  const live = await cuttable(page)
  await page.goto('/lots/1308')
  await live.hears(1308)
  const end = lotDialog(page).locator('time').first()
  const before = await end.getAttribute('datetime')

  await live.cut()
  await expect(reconnecting(page)).toBeVisible()
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  await expect(end).toHaveAttribute('datetime', before!)
  live.restore()

  await expect(end).not.toHaveAttribute('datetime', before!, back)
  await expect(reconnecting(page)).toHaveCount(0)
  expect(Date.parse((await end.getAttribute('datetime'))!)).toBeGreaterThan(Date.parse(before!))
})

test('an amount already typed stays through a cut', async ({ browser, baseURL }) => {
  const page = await theosPage(browser, baseURL!)
  const live = await cuttable(page)
  await page.goto('/lots/1308')
  await live.hears(1308)
  await field(page).fill('$135,000')

  await live.cut()
  await expect(reconnecting(page)).toBeVisible()
  await expect(field(page)).toHaveValue('$135,000')
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  live.restore()
  await expect(lotDialog(page)).toContainText('$129,500', back)
  await expect(field(page)).toHaveValue('$135,000')
  await expect(reviewButton(page)).toBeEnabled()
})

test('cut it during review: Confirm bid is disabled and the amount is kept', async ({
  browser,
  baseURL,
}) => {
  const page = await theosPage(browser, baseURL!)
  const live = await cuttable(page)
  await page.goto('/lots/1308')
  await live.hears(1308)
  await field(page).fill('$135,000')
  await reviewButton(page).click()
  const review = page.getByRole('dialog', { name: 'Review bid' })
  const confirm = review.getByRole('button', { name: 'Confirm bid' })
  await expect(confirm).toBeEnabled()

  await live.cut()
  await expect(confirm).toBeDisabled()
  await expect(review).toContainText('$135,000')
  await expect(review.getByText('You can bid again once we’re back.')).toBeVisible()

  live.restore()
  await expect(confirm).toBeEnabled(back)
  await expect(review).toContainText('$135,000')
  await review.getByRole('button', { name: 'Edit bid' }).click()
  await expect(field(page)).toHaveValue('$135,000')
})

test('a cut shorter than a second loses no update', async ({ browser, baseURL }) => {
  const page = await theosPage(browser, baseURL!)
  const live = await cuttable(page)
  await page.goto('/lots/1308')
  await live.hears(1308)
  const connections = live.connections.length

  await live.cut()
  const placing = bid(baseURL!, 'priya@example.com', 1308, 131_000)
  await page.waitForTimeout(300)
  live.restore()
  await placing
  await expect.poll(() => live.connections.length, back).toBeGreaterThan(connections)
  await expect(lotDialog(page)).toContainText('$129,500', back)
  await expect(lotDialog(page)).toContainText('48 bids')
  await expect(reconnecting(page)).toHaveCount(0)
})
