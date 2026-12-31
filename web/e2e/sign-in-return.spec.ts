// A signed-out person sent to sign in from an order or from Settings returns there (BUG-177,
// BUG-37: JRN-5 step 2, REQ-7 AC4, REQ-8 AC1). Only this site's own paths are followed.
import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { loadSampleData } from './support/session.ts'

const password = 'sample-password'

/**
 * Waits until React has attached the form's submit handler; a click before then would send the
 * plain HTML form instead.
 */
async function formReady(form: Locator) {
  const attached = (element: Element) =>
    Object.keys(element).some((key) => key.startsWith('__reactProps$'))
  await expect.poll(() => form.evaluate(attached)).toBe(true)
}

/** The sample Technics order's address, which the won and sold emails open. */
function technicsOrder() {
  const code =
    'import os, psycopg\n' +
    'print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
    '"SELECT orders.id FROM orders JOIN auctions ON auctions.id = auction_id' +
    ' JOIN listings ON listings.id = listing_id WHERE lot_number = 1254").fetchone()[0])'
  const id = execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code], {
    encoding: 'utf8',
  }).trim()
  return `/orders/${id}`
}

async function signInHere(page: Page, email = 'priya@example.com') {
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Sign in')
  await formReady(page.getByRole('main').locator('form'))
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Sign in' }).click()
}

test.beforeAll(() => {
  loadSampleData()
})

test.beforeEach(async ({ context }) => {
  await context.clearCookies()
})

test('an order opened signed out opens again after signing in', async ({ page }) => {
  const order = technicsOrder()
  await page.goto(order)
  await expect(page).toHaveURL(`/sign-in?next=${encodeURIComponent(order)}`)
  await signInHere(page)
  await expect(page).toHaveURL(order)
  await expect(page.getByRole('main')).toContainText('Technics SL-1200 MK2')
})

test('Settings opened signed out, as from Turn off in an email, opens after signing in', async ({
  page,
}) => {
  await page.goto('/settings')
  await expect(page).toHaveURL(`/sign-in?next=${encodeURIComponent('/settings')}`)
  await signInHere(page)
  await expect(page).toHaveURL('/settings')
  await expect(page).toHaveTitle('Settings · Lotline')
})

for (const elsewhere of [
  '//other.example',
  'https://other.example/orders/1',
  '/\\other.example',
  '/%09/other.example',
  'orders/1',
  'javascript:alert(1)',
]) {
  test(`a sign-in asked to return to ${elsewhere} opens the browse page`, async ({ page }) => {
    await page.goto(`/sign-in?next=${encodeURIComponent(elsewhere)}`)
    await signInHere(page)
    await expect(page).toHaveURL('/')
  })
}

// A tab the browser drops, and dot segments that leave a path starting with //, as another site.
for (const elsewhere of ['/\t/other.example', '/.//other.example', '/x/..//other.example']) {
  test(`a sign-in asked to return to ${JSON.stringify(elsewhere)} opens the browse page`, async ({
    page,
  }) => {
    await page.goto(`/sign-in?next=${encodeURIComponent(elsewhere)}`)
    await signInHere(page)
    await expect(page).toHaveURL('/')
  })
}

test('a plain sign-in opens the browse page, as before', async ({ page }) => {
  await page.goto('/sign-in')
  await signInHere(page)
  await expect(page).toHaveURL('/')
})
