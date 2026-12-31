// Check your email breaks a long address, so nothing scrolls sideways and all of it can be read
// (BUG-392: REQ-14 AC1).
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

const root = new URL('../../', import.meta.url).pathname
// 64 + 1 + 185 + 4: the longest address the app takes.
const long = `${'a'.repeat(64)}@${'b'.repeat(185)}.com`
const sentence = `We sent a link to ${long}. Open it within 24 hours to confirm your email.`

/**
 * Waits until React has attached the form's submit handler; a click before then would send the
 * plain HTML form instead.
 */
async function formReady(form: Locator) {
  const attached = (element: Element) =>
    Object.keys(element).some((key) => key.startsWith('__reactProps$'))
  await expect.poll(() => form.evaluate(attached)).toBe(true)
}

/** Makes an invite whose email has gone out, and returns the address of its link. */
function invite(token: string) {
  const hash = createHash('sha256').update(token).digest('hex')
  const code =
    'import os, psycopg, sys\n' +
    'psycopg.connect(os.environ["DATABASE_URL"], autocommit=True).execute(sys.argv[1])'
  const statement = `WITH line AS (
       INSERT INTO admin_actions (admin_id, action)
       SELECT id, 'invite' FROM users WHERE email = 'admin@example.com' RETURNING id
     )
     INSERT INTO invites (email, token_hash, admin_action_id, expires_at)
     SELECT 'invited@example.com', '${hash}', id, now() + interval '7 days' FROM line`
  execFileSync('uv', ['run', '--quiet', '--directory', '../api', 'python', '-c', code, statement])
  return `/join?token=${token}`
}

async function expectNoSidewaysScroll(page: Page) {
  const sizes = await page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    view: document.documentElement.clientWidth,
  }))
  expect(sizes.scroll).toBeLessThanOrEqual(sizes.view)
}

test.beforeEach(() => {
  truncate('users CASCADE')
  loadSampleData()
  execFileSync('bin/sample-admin', { cwd: root })
})

test('a 254-character address fits Check your email at 390 and 1280', async ({ page }) => {
  expect(long).toHaveLength(254)
  await page.goto(invite('long-address'))
  const main = page.getByRole('main')
  await formReady(main.locator('form'))
  const typed = ['Lena Longaddress', long, 'correct horse battery', 'correct horse battery']
  for (const [index, label] of ['Display name', 'Email', 'Password', 'Password again'].entries()) {
    await main.getByLabel(label, { exact: true }).fill(typed[index])
  }
  await main.getByRole('button', { name: 'Create account' }).click()
  await expect(page).toHaveURL('/check-email')

  const text = main.getByText(sentence, { exact: true })
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 800 })
    await expect(text).toBeVisible()
    await expectNoSidewaysScroll(page)
    // Every line of the sentence is inside the page's width.
    const box = await text.boundingBox()
    expect(box).not.toBeNull()
    expect(box!.x).toBeGreaterThanOrEqual(0)
    expect(box!.x + box!.width).toBeLessThanOrEqual(width)
    const overflows = await text.evaluate((node) => node.scrollWidth > node.clientWidth)
    expect(overflows).toBe(false)
  }
})
