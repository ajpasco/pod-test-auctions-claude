import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { type Browser, expect, type Page, request, test } from '@playwright/test'
import { loadSampleData, signIn } from './support/session.ts'

// Lot 1308 is at $128,500 with a hidden leader at $129,000. Priya's $131,000 leads at $129,500.
// Theo's $140,000 then leads at $131,500, so the field offers Priya $132,000.
const porsche = '1989 Porsche 911 Turbo'
const eames = 'Eames lounge chair and ottoman'
const root = new URL('../../', import.meta.url).pathname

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

/** Every live message the page sends and receives, from now on. */
function frames(page: Page) {
  const sent: string[] = []
  const heard: string[] = []
  page.on('websocket', (socket) => {
    socket.on('framesent', ({ payload }) => sent.push(String(payload)))
    socket.on('framereceived', ({ payload }) => heard.push(String(payload)))
  })
  return { sent, heard }
}

/** Waits until the page's live connection has said where `lot` stands. */
async function hears(heard: string[], lot: number, standing: string) {
  await expect
    .poll(() =>
      heard.some((frame) => {
        const message = JSON.parse(frame)
        return message.lot_number === lot && message.standing === standing
      }),
    )
    .toBe(true)
}

async function priyasPage(browser: Browser, baseURL: string) {
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  await signIn(context, baseURL, 'priya@example.com')
  return context.newPage()
}

const notices = (page: Page) => page.getByRole('region', { name: 'Notices' })
const notice = (page: Page, title: string) =>
  notices(page).getByRole('listitem').filter({ hasText: `You've been outbid on the ${title}.` })

test.beforeEach(() => {
  sql('TRUNCATE users, rate_limits CASCADE')
  loadSampleData()
})

test('outbid while on the lot, the status changes within a second, with words and an icon', async ({
  browser,
  baseURL,
}) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await priyasPage(browser, baseURL!)
  const { heard } = frames(page)
  await page.goto('/lots/1308')
  const lot = page.getByRole('dialog', { name: porsche })
  await expect(lot.getByRole('status').filter({ hasText: "You're winning" })).toBeVisible()
  await hears(heard, 1308, 'leading')

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  // The notice, in the dialog too, is a status of its own.
  const outbid = lot.getByRole('status').filter({ hasText: /^You've been outbid$/ })
  await expect(outbid).toBeVisible({ timeout: 1000 })
  await expect(outbid.locator('svg')).toBeVisible()
  await expect(lot.getByText("You're winning")).toBeHidden()
})

test('outbid while on another page, a notice names the lot and opens it ready to raise', async ({
  browser,
  baseURL,
}) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await priyasPage(browser, baseURL!)
  const { heard } = frames(page)
  await page.goto('/settings')
  await hears(heard, 1308, 'leading')

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await expect(notice(page, porsche)).toBeVisible({ timeout: 1000 })
  await notice(page, porsche).getByRole('link', { name: 'View lot' }).click()
  await expect(page).toHaveURL(/\/lots\/1308$/)
  await expect(page.getByText("You've been outbid", { exact: true })).toBeVisible()
  await expect(page.getByRole('textbox', { name: /maximum/ })).toHaveValue('$132,000')
  await expect(notice(page, porsche)).toBeHidden()
})

test('a leader who raises their own maximum gets no notice', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await priyasPage(browser, baseURL!)
  const { heard } = frames(page)
  await page.goto('/settings')
  await hears(heard, 1308, 'leading')

  await bid(baseURL!, 'priya@example.com', 1308, 150_000)
  await expect.poll(() => heard.length).toBeGreaterThan(1)
  await page.waitForTimeout(1000)
  await expect(page.getByText(/You've been outbid/)).toHaveCount(0)
})

test('outbid on two lots at once, both notices can be read and opened', async ({
  browser,
  baseURL,
}) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  await bid(baseURL!, 'priya@example.com', 1291, 6_000)
  const page = await priyasPage(browser, baseURL!)
  const { heard } = frames(page)
  await page.goto('/settings')
  await hears(heard, 1308, 'leading')
  await hears(heard, 1291, 'leading')

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await bid(baseURL!, 'theo@example.com', 1291, 7_000)
  await expect(notice(page, porsche)).toBeVisible({ timeout: 1000 })
  await expect(notice(page, eames)).toBeVisible({ timeout: 1000 })

  await notice(page, porsche).getByRole('link', { name: 'View lot' }).click()
  await expect(page).toHaveURL(/\/lots\/1308$/)
  await expect(notice(page, eames)).toBeVisible()
  await notice(page, eames).getByRole('link', { name: 'View lot' }).click()
  await expect(page).toHaveURL(/\/lots\/1291$/)
  await expect(page.getByText("You've been outbid", { exact: true })).toBeVisible()
  await expect(page.getByRole('textbox', { name: /maximum/ })).toHaveValue('$6,050')
})

test('another person on the same lot gets no status that is not theirs', async ({
  browser,
  baseURL,
}) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const context = await browser.newContext({ baseURL, timezoneId: 'America/New_York' })
  // The seller has not bid on their own lot.
  await signIn(context, baseURL!, 'garage@example.com')
  const page = await context.newPage()
  const { heard } = frames(page)
  await page.goto('/lots/1308')
  await expect.poll(() => heard.length).toBeGreaterThan(0)

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await expect(page.getByRole('dialog', { name: porsche })).toContainText('$131,500')
  // The seller bid on other sample lots, so only this lot's messages are checked.
  const about1308 = heard.filter((frame) => JSON.parse(frame).lot_number === 1308)
  expect(about1308.length).toBeGreaterThan(0)
  for (const frame of about1308) expect(frame).not.toContain('standing')
  await expect(page.getByText(/You've been outbid|You're winning/)).toHaveCount(0)
})

test('after signing out with the page open, status messages stop', async ({ browser, baseURL }) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await priyasPage(browser, baseURL!)
  const before = frames(page)
  await page.goto('/')
  await hears(before.heard, 1308, 'leading')

  await page.getByRole('button', { name: /Profile menu/ }).click()
  await page.getByRole('navigation', { name: 'Menu' }).getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('link', { name: 'Sign in' }).first()).toBeVisible()
  const after = frames(page)
  await expect.poll(() => after.sent.length).toBeGreaterThan(0)

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await expect.poll(() => after.heard.some((frame) => frame.includes('131500'))).toBe(true)
  await page.waitForTimeout(500)
  for (const frame of after.sent) expect(frame).not.toContain('ticket')
  for (const frame of after.heard) expect(frame).not.toContain('standing')
  await expect(page.getByText(/You've been outbid/)).toHaveCount(0)
})

test('a screen reader hears the notice, and the keyboard reaches and closes it', async ({
  browser,
  baseURL,
}) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const page = await priyasPage(browser, baseURL!)
  const { heard } = frames(page)
  await page.goto('/settings')
  await hears(heard, 1308, 'leading')
  // The live region is there before the notice, so its arrival is announced.
  const region = notices(page).getByRole('status')
  await expect(region).toBeAttached()

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await expect(region).toContainText(`You've been outbid on the ${porsche}.`, { timeout: 1000 })
  const close = notice(page, porsche).getByRole('button', { name: 'Close' })
  const view = notice(page, porsche).getByRole('link', { name: 'View lot' })
  await page.locator('body').focus()
  await page.keyboard.press('Tab')
  await expect(view).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(close).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(notice(page, porsche)).toHaveCount(0)
})

test('signed in through the form, the page says where they stand without a reload', async ({
  page,
  baseURL,
}) => {
  await bid(baseURL!, 'priya@example.com', 1308, 131_000)
  const { sent, heard } = frames(page)
  await page.goto('/sign-in')
  await page.waitForLoadState('networkidle')
  await page.getByLabel('Email').fill('priya@example.com')
  await page.getByLabel('Password').fill('sample-password')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('button', { name: /Profile menu/ })).toBeVisible()
  await hears(heard, 1308, 'leading')
  expect(sent.some((frame) => frame.includes('ticket'))).toBe(true)

  await bid(baseURL!, 'theo@example.com', 1308, 140_000)
  await expect(notice(page, porsche)).toBeVisible({ timeout: 1000 })
})

for (const { name, width, height } of [
  { name: 'desktop', width: 1280, height: 800 },
  { name: 'phone', width: 390, height: 844 },
]) {
  test(`on a ${name}, the notice sits above the lot, clear of it and its close button`, async ({
    browser,
    baseURL,
  }) => {
    await bid(baseURL!, 'priya@example.com', 1308, 131_000)
    const page = await priyasPage(browser, baseURL!)
    await page.setViewportSize({ width, height })
    const { heard } = frames(page)
    await page.goto('/lots/1308')
    const lot = page.getByRole('dialog', { name: porsche })
    await hears(heard, 1308, 'leading')

    await bid(baseURL!, 'theo@example.com', 1308, 140_000)
    await expect(notice(page, porsche)).toBeVisible({ timeout: 1000 })
    // The mockup (#b-outbid) puts the notice above the dialog, apart from it, with all of it on screen.
    await expect
      .poll(async () => {
        const above = (await notices(page).getByRole('list').boundingBox())!
        const box = (await lot.boundingBox())!
        return above.y + above.height <= box.y && box.y + box.height <= height
      })
      .toBe(true)
    // The dialog's own close button comes first; the notice's is inside the dialog too.
    await lot.getByRole('button', { name: 'Close' }).first().click({ trial: true, timeout: 1000 })
  })
}
