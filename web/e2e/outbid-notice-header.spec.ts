import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { expect, type Locator, type Page, request, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-85, BUG-141: at 390 the outbid notice leaves the header's account button, the bell and the
// menu reachable, on every page, with one notice or two (REQ-5 AC5, REQ-29 AC8). With a lot open
// it still sits above the dialog, clear of it and its Close, which web/e2e/outbid.spec.ts checks.

// Lot 1308 is at $128,500 with a hidden leader at $129,000; lot 1291 at $5,800 or so. Priya leads
// both, then Theo outbids her on each.
const porsche = '1989 Porsche 911 Turbo'
const eames = 'Eames lounge chair and ottoman'
const root = new URL('../../', import.meta.url).pathname

test.use({ timezoneId: 'America/New_York' })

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

/** Every live message the page receives, from now on. */
function heard(page: Page) {
  const frames: string[] = []
  page.on('websocket', (socket) => socket.on('framereceived', ({ payload }) => frames.push(String(payload))))
  return frames
}

/** Waits until the page's live connection has said Priya leads `lot`. */
async function leads(frames: string[], lot: number) {
  await expect
    .poll(() =>
      frames.some((frame) => {
        const message = JSON.parse(frame)
        return message.lot_number === lot && message.standing === 'leading'
      }),
    )
    .toBe(true)
}

const header = (page: Page) => page.getByRole('banner')
const account = (page: Page) => header(page).getByRole('button', { name: /^Profile menu/ })
const bell = (page: Page) => header(page).getByRole('button', { name: /^Notifications/ })
const menu = (page: Page) => header(page).getByRole('button', { name: 'Menu', exact: true })
const notice = (page: Page, title: string) =>
  page
    .getByRole('region', { name: 'Notices' })
    .getByRole('listitem')
    .filter({ hasText: `You've been outbid on the ${title}.` })

/** Whether what is under the control's centre is the control itself, so a tap there reaches it. */
const reachable = (control: Locator) =>
  control.evaluate((element) => {
    const box = element.getBoundingClientRect()
    const under = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2)
    return under !== null && element.contains(under)
  })

/** Priya on Settings at 390, outbid on the Porsche, and on the Eames too when `both`. */
async function outbidOnSettings(page: Page, baseURL: string, both: boolean) {
  await bid(baseURL, 'priya@example.com', 1308, 131_000)
  if (both) await bid(baseURL, 'priya@example.com', 1291, 6_000)
  await signIn(page.context(), baseURL, 'priya@example.com')
  await page.setViewportSize({ width: 390, height: 844 })
  const frames = heard(page)
  await page.goto('/settings')
  await leads(frames, 1308)
  if (both) await leads(frames, 1291)
  await bid(baseURL, 'theo@example.com', 1308, 140_000)
  await expect(notice(page, porsche)).toBeVisible()
  if (both) {
    await bid(baseURL, 'theo@example.com', 1291, 7_000)
    await expect(notice(page, eames)).toBeVisible()
  }
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('at 390, with an outbid notice on Settings, the account button opens its menu', async ({ page, baseURL }) => {
  await outbidOnSettings(page, baseURL!, false)
  expect(await reachable(account(page))).toBe(true)
  await account(page).click()
  await expect(account(page)).toHaveAttribute('aria-expanded', 'true')
  await expect(header(page).getByRole('navigation', { name: 'Menu' })).toBeVisible()
  await expect(notice(page, porsche)).toBeVisible()
})

test('at 390, with two notices, the account button, the bell and the menu can still be selected', async ({
  page,
  baseURL,
}) => {
  await outbidOnSettings(page, baseURL!, true)
  for (const [name, control] of [
    ['account', account(page)],
    ['bell', bell(page)],
    ['menu', menu(page)],
  ] as const) {
    expect(await reachable(control), name).toBe(true)
  }
  // Each opens what it opens, one after another, with both notices still showing.
  await menu(page).click()
  await expect(menu(page)).toHaveAttribute('aria-expanded', 'true')
  await page.keyboard.press('Escape')
  await expect(menu(page)).toHaveAttribute('aria-expanded', 'false')
  await bell(page).click()
  await expect(page.getByRole('dialog', { name: 'Notifications' })).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(page.getByRole('dialog', { name: 'Notifications' })).toHaveCount(0)
  await account(page).click()
  await expect(account(page)).toHaveAttribute('aria-expanded', 'true')
  await expect(notice(page, porsche)).toBeVisible()
  await expect(notice(page, eames)).toBeVisible()
})
