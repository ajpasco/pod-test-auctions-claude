import { execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { expect, type Locator, type Page, request, test, type WebSocketRoute } from '@playwright/test'
import { truncate } from './support/database.ts'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-81: the bid form and its review follow the live lot (REQ-3 AC8 and AC10, REQ-5 AC1 and
// AC2, REQ-21 AC4). BUG-152, BUG-143, BUG-137 and BUG-174.
//
// Lot 1308 has 47 bids, a price of $128,500 and Theo leading with a hidden maximum of $129,000.
// Lot 1309 has 12 bids and a price of $290, with Maximiliana or Stuttgart Garage leading at $310.
// Lot 1291 has 26 bids and a price of $4,650, with Theo or Stuttgart Garage leading at $5,000.

const root = new URL('../../', import.meta.url).pathname
// What the live connection brings shows within a second (REQ-5 AC1).
const second = { timeout: 1000 }

const lotDialog = (page: Page) => page.getByRole('dialog').first()
const review = (page: Page) => page.getByRole('dialog', { name: 'Review bid' })
const receipt = (page: Page) => page.getByRole('dialog', { name: 'Bid accepted' })
const moved = (page: Page) => page.getByRole('dialog', { name: 'The price has moved' })
const maximumField = (page: Page) => lotDialog(page).getByRole('textbox', { name: /maximum/i })
const confirmButton = (page: Page) => review(page).getByRole('button', { name: 'Confirm bid' })
/** The value beside a label in a description list, such as "Current bid". */
const valueOf = (scope: Locator, label: string) => scope.getByText(label, { exact: true }).locator('..')

test.use({ timezoneId: 'America/New_York' })

function sql(statement: string) {
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
}

/** A bid through the API, as `email`'s own browser would send it. */
async function apiBid(baseURL: string, email: string, lot: number, dollars: number) {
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

/**
 * Opens the lot and waits until the live connection has sent its state, so that a change made
 * after this reaches the page.
 */
async function openLot(page: Page, lot: number) {
  const followed = new Promise<void>((resolve) => {
    page.on('websocket', (socket) =>
      socket.on('framereceived', ({ payload }) => {
        try {
          if (JSON.parse(String(payload)).lot_number === lot) resolve()
        } catch {
          // Not a lot's state.
        }
      }),
    )
  })
  await page.goto(`/lots/${lot}`)
  await expect(lotDialog(page).getByRole('button', { name: 'Review bid' })).toBeVisible()
  await followed
}

async function reviewBid(page: Page, amount: string) {
  await maximumField(page).fill(amount)
  await lotDialog(page).getByRole('button', { name: 'Review bid' }).click()
  await expect(review(page)).toBeVisible()
}

/** Puts the page's live connection through a switch: `cut` ends it and refuses new ones. */
async function cuttable(page: Page) {
  let cut = false
  const open: WebSocketRoute[] = []
  await page.routeWebSocket(/\/ws$/, (socket) => {
    if (cut) {
      void socket.close()
      return
    }
    socket.connectToServer()
    open.push(socket)
  })
  return {
    async cut() {
      cut = true
      for (const socket of open.splice(0)) await socket.close()
    },
  }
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

test("another bidder's bid moves the open lot's field, its minimum and its hint, with no reload", async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1309)
  await expect(maximumField(page)).toHaveValue('$295')
  await expect(lotDialog(page)).toContainText('Enter $295 or more.')
  let reloads = 0
  page.on('framenavigated', (frame) => {
    if (frame === page.mainFrame()) reloads++
  })

  // Whoever leads at $310, Maximiliana ends up leading at $405, one increment above Garage's $400.
  await apiBid(baseURL!, 'garage@example.com', 1309, 400)
  await apiBid(baseURL!, 'maximiliana.f@example.com', 1309, 500)
  await expect(valueOf(lotDialog(page), 'Current bid')).toContainText('$405', second)
  await expect(maximumField(page)).toHaveValue('$410', second)
  await expect(lotDialog(page)).toContainText('Enter $410 or more.', second)
  await expect(lotDialog(page)).not.toContainText('Enter $295 or more.')

  // The new minimum is the one checked.
  await maximumField(page).fill('$405')
  await lotDialog(page).getByRole('button', { name: 'Review bid' }).click()
  await expect(lotDialog(page)).toContainText('Enter $410 to $1,000,000.')
  await expect(review(page)).toHaveCount(0)
  expect(reloads).toBe(0)
})

test('an open review shows the current bid after another bid', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1308)
  await reviewBid(page, '$200,000')
  await expect(valueOf(review(page), 'Current bid')).toContainText('$128,500')

  // Maximiliana's $140,000 passes Theo's $129,000: the price is $129,500.
  await apiBid(baseURL!, 'maximiliana.f@example.com', 1308, 140_000)
  await expect(valueOf(review(page), 'Current bid')).toContainText('$129,500', second)
  await expect(review(page)).toContainText('$200,000')
  await checkScreens(page)
})

test('a bid before the review: the field moved, and the review shows the new price', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'theo@example.com')
  await openLot(page, 1291)
  // Priya's $6,200 passes the $5,000 leader: the price is $5,025, so Theo may enter $5,050.
  await apiBid(baseURL!, 'priya@example.com', 1291, 6_200)
  await expect(lotDialog(page)).toContainText('Enter $5,050 or more.', second)
  await reviewBid(page, '$6,500')
  await expect(valueOf(review(page), 'Current bid')).toContainText('$5,025')
  await expect(valueOf(review(page), 'Your maximum')).toContainText('$6,500')
})

test('outbid with the lot open: the outbid form, its minimum, and the outbid review', async ({
  page,
  context,
  baseURL,
}) => {
  await apiBid(baseURL!, 'priya@example.com', 1308, 131_000)
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1308)
  await expect(lotDialog(page).getByRole('textbox', { name: 'Raise your maximum' })).toBeVisible()

  // Theo's $140,000 passes Priya's $131,000: the price is $131,500.
  await apiBid(baseURL!, 'theo@example.com', 1308, 140_000)
  const lot = lotDialog(page)
  await expect(lot.getByRole('status').filter({ hasText: /^You've been outbid$/ })).toBeVisible(second)
  const field = lot.getByRole('textbox', { name: 'Your maximum', exact: true })
  await expect(field).toHaveValue('$132,000', second)
  await expect(lot).toContainText('Enter $132,000 or more.', second)
  await expect(lot.getByText('Your maximum is $131,000.', { exact: true })).toBeVisible()
  await expect(lot.getByRole('textbox', { name: 'Raise your maximum' })).toHaveCount(0)
  await expect(lot).not.toContainText('You can raise it, not lower it.')

  await lot.getByRole('button', { name: 'Review bid' }).click()
  const check = review(page)
  await expect(valueOf(check, 'Your maximum')).toContainText('$132,000')
  await expect(check.getByText('New maximum', { exact: true })).toHaveCount(0)
  await expect(valueOf(check, 'Current bid')).toContainText('$131,500')
  await checkScreens(page)
})

test('after "The price has moved", another bid: the refusal and the next review show the current price', async ({
  page,
  context,
  baseURL,
}) => {
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1308)
  await reviewBid(page, '$131,000')
  // Maximiliana leads at $129,500, then Theo's $135,000 makes the price $131,500.
  await apiBid(baseURL!, 'maximiliana.f@example.com', 1308, 131_000)
  await apiBid(baseURL!, 'theo@example.com', 1308, 135_000)
  await confirmButton(page).click()
  const dialog = moved(page)
  await expect(dialog).toContainText('Current bid $131,500')
  await expect(dialog).toContainText('Enter $132,000 to $1,000,000.')

  // Maximiliana's $150,000 makes it $135,500, so the range starts at $136,000.
  await apiBid(baseURL!, 'maximiliana.f@example.com', 1308, 150_000)
  await expect(dialog).toContainText('Current bid $135,500', second)
  await expect(dialog).toContainText('Enter $136,000 to $1,000,000.', second)

  // An amount in the old range only is refused here, with the current one.
  const field = dialog.getByRole('textbox', { name: 'Your maximum' })
  await field.fill('$133,000')
  await dialog.getByRole('button', { name: 'Review bid' }).click()
  await expect(dialog).toContainText('Enter $136,000 to $1,000,000.')
  await expect(review(page)).toHaveCount(0)

  await field.fill('$140,000')
  await dialog.getByRole('button', { name: 'Review bid' }).click()
  await expect(valueOf(review(page), 'Current bid')).toContainText('$135,500')
  await expect(review(page)).not.toContainText('$131,500')
  await confirmButton(page).click()
  await expect(receipt(page)).toContainText("You're winning")
})

test('a late bid extends the lot while its review is open: Time left counts to the new end', async ({
  page,
  context,
  baseURL,
}) => {
  sql(
    "UPDATE auctions SET ends_at = date_trunc('milliseconds', clock_timestamp() + interval '20 seconds') " +
      'FROM listings WHERE listings.id = auctions.listing_id AND listings.lot_number = 1308',
  )
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1308)
  await reviewBid(page, '$200,000')
  const left = valueOf(review(page), 'Time left').locator('time')
  await expect(left).toHaveText(/^\d{1,2}s$/)

  // A bid in the last two minutes moves the end to two minutes after it.
  await apiBid(baseURL!, 'maximiliana.f@example.com', 1308, 140_000)
  await expect(left).toHaveText(/^1m \d\ds$|^2m 00s$/, second)
  await expect(review(page).getByRole('button', { name: 'Confirm bid' })).toBeEnabled()
})

test('the connection drops with a review open: Last known bid and end, and no Confirm bid', async ({
  page,
  context,
  baseURL,
}) => {
  const live = await cuttable(page)
  await signIn(context, baseURL!, 'priya@example.com')
  await openLot(page, 1308)
  await reviewBid(page, '$131,000')
  await expect(valueOf(review(page), 'Current bid')).toContainText('$128,500')

  await live.cut()
  const check = review(page)
  await expect(valueOf(check, 'Last known bid')).toContainText('$128,500')
  await expect(check.getByText('Last known end', { exact: true })).toBeVisible()
  await expect(check.getByText('Current bid', { exact: true })).toHaveCount(0)
  await expect(check.getByText('Time left', { exact: true })).toHaveCount(0)
  await expect(confirmButton(page)).toBeDisabled()
  await checkScreens(page)
})
