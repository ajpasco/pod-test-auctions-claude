import { randomUUID } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, request, test, type WebSocketRoute } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// BUG-294 (and BUG-281). On a 320 by 568, 360 by 640 or 375 by 667 phone with the bid form open, a
// bidder who is winning or outbid, or who sees Reconnecting, gets a photo 60 pixels tall (48 before BUG-288). Lot 1308,
// the Porsche, has four photos, a price of $128,500 and a hidden leader at $129,000: Priya's $129,000
// is outbid (the earlier bid leads) and her $140,000 is winning.
const porsche = '1989 Porsche 911 Turbo'
const root = new URL('../../', import.meta.url).pathname
const shots = new URL('../../.pod/screenshots/BUG-294/', import.meta.url).pathname

test.use({ timezoneId: 'America/New_York' })

type Box = { x: number; y: number; width: number; height: number }

const box = async (where: Locator) => (await where.boundingBox())!

/** Whether two boxes share no pixel. */
const apart = (a: Box, b: Box) =>
  a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y

/** How many lines the text takes. */
const lines = (where: Locator) =>
  where.evaluate((element) => {
    const tops = new Set<number>()
    const range = document.createRange()
    range.selectNodeContents(element)
    for (const rect of range.getClientRects()) if (rect.width > 0) tops.add(Math.round(rect.bottom))
    return tops.size
  })

/** Whether the element itself is what shows at each corner of its text and at its centre: not hidden
 * under the heart or anything else, and not cut off by the photo's edge. */
const seen = (where: Locator) =>
  where.evaluate((element) => {
    const range = document.createRange()
    range.selectNodeContents(element)
    const { left, top, right, bottom } = range.getBoundingClientRect()
    const points = [
      [(left + right) / 2, (top + bottom) / 2],
      [left + 1, top + 1],
      [right - 1, top + 1],
      [left + 1, bottom - 1],
      [right - 1, bottom - 1],
    ]
    return points.every(([x, y]) => {
      const found = document.elementFromPoint(x, y)
      return found !== null && (found === element || element.contains(found))
    })
  })

/** A bid through the API, as Priya's own browser would send it. */
async function bid(baseURL: string, email: string, dollars: number) {
  const token = execFileSync('bin/sample-session', [email], { cwd: root, encoding: 'utf8' }).trim()
  const api = await request.newContext({
    baseURL,
    extraHTTPHeaders: { Cookie: `lotline_session=${token}`, Origin: baseURL },
  })
  const { csrf_token } = await (await api.get('/api/session')).json()
  const { auction_id } = await (await api.get('/api/lots/1308')).json()
  const answer = await api.post(`/api/auctions/${auction_id}/bids`, {
    headers: { 'X-CSRF-Token': csrf_token },
    data: { maximum_cents: dollars * 100, client_token: randomUUID() },
  })
  expect(answer.status(), await answer.text()).toBe(201)
  await api.dispose()
}

/** Lets the page's live connection open, and ends it and every later one once `cut` is called. */
async function cuttable(page: Page) {
  let cut = false
  const open: WebSocketRoute[] = []
  await page.routeWebSocket(/\/ws$/, (socket) => {
    if (cut) {
      void socket.close()
      return
    }
    open.push(socket)
    socket.connectToServer()
  })
  return async () => {
    cut = true
    for (const socket of open.splice(0)) await socket.close()
  }
}

const lotDialog = (page: Page) => page.getByRole('dialog', { name: porsche })

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

for (const [state, message, dollars] of [
  ['outbid', "You've been outbid", 129_000],
  ['winning', "You're winning", 140_000],
  ['reconnecting', 'Reconnecting', null],
] as const) {
  test(`"1 of 4" shows clear of every control on a 60 pixel photo, ${state}, bid form open`, async ({
    page,
    context,
    baseURL,
  }) => {
    await signIn(context, baseURL!, 'priya@example.com')
    if (dollars) await bid(baseURL!, 'priya@example.com', dollars)
    const cut = await cuttable(page)
    for (const [width, height] of [
      [320, 568],
      [360, 640],
      [375, 667],
    ]) {
      const size = `${width}×${height}, ${state}`
      await page.setViewportSize({ width, height })
      await page.goto('/lots/1308')
      await page.waitForLoadState('networkidle')
      const lot = lotDialog(page)
      await expect(lot.getByRole('button', { name: 'Review bid' }), size).toBeVisible()
      if (!dollars) await cut()
      const status = lot.getByRole('status').filter({ hasText: new RegExp(`^${message}`) })
      await expect(status, size).toBeVisible()
      const image = lot.getByRole('img', { name: /photo 1 of 4/ })
      // The state this bug is about: the photo at its lowest.
      expect(Math.round((await box(image)).height), size).toBe(60)
      await page.screenshot({ path: `${shots}after-${state}-${width}x${height}.png` })

      const place = lot.getByText('1 of 4', { exact: true })
      await expect(place, size).toBeVisible()
      await expect(place, size).toBeInViewport({ ratio: 1 })
      expect(await seen(place), `${size}: the place is covered or cut off`).toBe(true)
      expect(await lines(place), size).toBe(1)

      const parts = [
        ['Watch', lot.getByRole('button', { name: /^(Watch|Stop watching) / })],
        ['Close', page.getByRole('button', { name: 'Close', exact: true })],
        ['Zoom', lot.getByRole('button', { name: 'Zoom photo', exact: true })],
        ['Previous', lot.getByRole('button', { name: 'Previous photo', exact: true })],
        ['Next', lot.getByRole('button', { name: 'Next photo', exact: true })],
        ['title', lot.getByRole('heading', { name: porsche })],
        ['status', status],
        ['place', place],
      ] as const
      const boxes = []
      for (const [name, part] of parts) {
        await expect(part, `${size}: ${name}`).toBeVisible()
        boxes.push({ name, ...(await box(part)) })
      }
      const overlaps = []
      for (const [at, a] of boxes.entries()) {
        for (const b of boxes.slice(at + 1)) if (!apart(a, b)) overlaps.push(`${a.name} overlaps ${b.name}`)
      }
      expect(overlaps, size).toEqual([])
      await checkScreen(page)
    }
  })
}
