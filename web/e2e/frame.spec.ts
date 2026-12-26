import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { startParts } from './support/parts-app.ts'
import { checkScreen, screenProblems } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

const failed = "That didn't go through. Try again."

let parts: Awaited<ReturnType<typeof startParts>>

test.beforeAll(async () => {
  test.setTimeout(180_000)
  parts = await startParts()
})

test.afterAll(() => parts?.stop())

/** Opens the page of shared parts and waits until its buttons work. */
async function openParts(page: Page, width = 1280, query = '') {
  await page.setViewportSize({ width, height: 700 })
  await page.goto(parts.url + query)
  await page.waitForLoadState('networkidle')
}

async function expectFocusSeen(control: Locator) {
  await expect(control).toBeFocused()
  await expect(control).toHaveCSS('outline-style', 'solid')
  await expect(control).toHaveCSS('outline-width', '3px')
}

const menuButton = (page: Page) => page.getByRole('button', { name: 'Menu', exact: true })
const menu = (page: Page) => page.getByRole('navigation', { name: 'Menu' })

test('navigation is in the header from 961 pixels and in a menu below', async ({ page }) => {
  for (const width of [1280, 961, 960, 768, 390]) {
    await openParts(page, width)
    const inline = page.getByRole('navigation', { name: 'Main' })
    if (width > 960) {
      await expect(inline.getByRole('link')).toHaveText(['First feature', 'Second feature', 'Third feature'])
      await expect(inline.getByRole('link', { name: 'First feature' })).toHaveAttribute('aria-current', 'page')
      await expect(menuButton(page)).toBeHidden()
    } else {
      await expect(inline).toBeHidden()
      await expect(menu(page)).toBeHidden()
      await menuButton(page).click()
      // A visitor's menu ends with Sign in, as the mockup's v-menu draws it (BUG-25).
      await expect(menu(page).getByRole('link')).toHaveText(['First feature', 'Second feature', 'Third feature', 'Sign in'])
      await expect(menu(page).getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/sign-in')
      // The header stays as it was while the menu is open (BUG-3).
      await expect(page.getByRole('link', { name: 'Lotline' })).toBeVisible()
      await expect(menuButton(page)).toBeVisible()
    }
    await checkScreen(page)
  }
})

test('the header is 80 pixels high, and 67 on a phone', async ({ page }) => {
  for (const [width, height] of [[1280, 80], [390, 67]]) {
    await openParts(page, width)
    expect((await page.getByRole('banner').boundingBox())?.height).toBe(height)
  }
})

test('a signed-in person also sees the features meant for them', async ({ page, context }) => {
  loadSampleData()
  await signIn(context, parts.url, 'priya@example.com')
  await openParts(page)
  const main = ['First feature', 'Second feature', 'Third feature', 'Signed-in feature']
  await expect(page.getByRole('navigation', { name: 'Main' }).getByRole('link')).toHaveText(main)
  await openParts(page, 390)
  await menuButton(page).click()
  await expect(menu(page).getByRole('link')).toHaveText([...main, 'Profile feature'])
  await checkScreen(page)
})

test('a short header link is at least 44 pixels wide, with its text in the middle', async ({ page, context }) => {
  loadSampleData()
  execFileSync('../bin/sample-admin')
  await signIn(context, parts.url, 'admin@example.com')
  await openParts(page)
  const link = page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Sell', exact: true })
  const box = (await link.boundingBox())!
  expect(box.width).toBeGreaterThanOrEqual(44)
  const textMiddle = await link.evaluate((element) => {
    const range = document.createRange()
    range.selectNodeContents(element)
    const text = range.getBoundingClientRect()
    return text.x + text.width / 2
  })
  expect(Math.abs(textMiddle - (box.x + box.width / 2))).toBeLessThan(0.5)
  await checkScreen(page)
})

test('the menu holds focus, and Escape gives it back to its button', async ({ page }) => {
  await openParts(page, 390)
  await page.keyboard.press('Tab')
  await expectFocusSeen(page.getByRole('link', { name: 'Lotline' }))
  await page.keyboard.press('Tab')
  // The search icon sits before the menu, as in the mockup.
  await expectFocusSeen(page.getByRole('button', { name: 'Search', exact: true }))
  await page.keyboard.press('Tab')
  await expectFocusSeen(menuButton(page))
  await page.keyboard.press('Enter')
  await expect(menuButton(page)).toHaveAttribute('aria-expanded', 'true')
  const links = menu(page).getByRole('link')
  for (let round = 0; round < 2; round++) {
    for (const link of await links.all()) {
      await page.keyboard.press('Tab')
      await expectFocusSeen(link)
    }
    await page.keyboard.press('Tab')
    await expectFocusSeen(menuButton(page))
  }
  await page.keyboard.press('Shift+Tab')
  await expectFocusSeen(links.last())
  await page.keyboard.press('Escape')
  await expect(menu(page)).toBeHidden()
  await expectFocusSeen(menuButton(page))
})

test('the menu closes when a link or anything outside it is chosen', async ({ page }) => {
  await openParts(page, 390)
  await menuButton(page).click()
  // The left end of the heading: the open menu covers its middle.
  await page.getByRole('heading', { name: 'Shared parts' }).click({ position: { x: 5, y: 5 } })
  await expect(menu(page)).toBeHidden()
  await menuButton(page).click()
  await menu(page).getByRole('link', { name: 'First feature' }).click()
  await expect(menu(page)).toBeHidden()
})

for (const [name, widest] of [['small', 472], ['lot', 970]] as const) {
  test(`the ${name} dialog keeps to its size, holds focus and closes with Escape`, async ({ page }) => {
    for (const width of [1280, 768, 390]) {
      await openParts(page, width)
      const opener = page.getByRole('button', { name: `Open ${name} dialog` })
      await opener.focus()
      await page.keyboard.press('Enter')
      const dialog = page.getByRole('dialog', { name: `${name} dialog` })
      await expect(dialog).toBeVisible()

      const box = (await dialog.boundingBox())!
      expect(box.width).toBeLessThanOrEqual(widest)
      if (width > widest) expect(box.width).toBeCloseTo(widest, 0)
      expect(box.height).toBeLessThanOrEqual(700 * 0.9)
      await checkScreen(page)

      const close = dialog.getByRole('button', { name: 'Close' })
      const field = dialog.getByLabel('Your maximum')
      const confirm = dialog.getByRole('button', { name: 'Confirm' })
      await expectFocusSeen(close)
      await expect(confirm).not.toBeInViewport()
      for (let round = 0; round < 2; round++) {
        await page.keyboard.press('Tab')
        await expectFocusSeen(field)
        await page.keyboard.press('Tab')
        await expectFocusSeen(confirm)
        // It scrolled inside the dialog, and the close button stayed.
        await expect(confirm).toBeInViewport({ ratio: 0.9 })
        await expect(close).toBeInViewport({ ratio: 0.9 })
        await page.keyboard.press('Tab')
        await expectFocusSeen(close)
      }
      await page.keyboard.press('Shift+Tab')
      await expectFocusSeen(confirm)

      await page.keyboard.press('Escape')
      await expect(dialog).toBeHidden()
      await expectFocusSeen(opener)
    }
  })
}

test('a countdown ticks by itself and is red only below 15 minutes', async ({ page }) => {
  const ends = Date.parse('2030-01-01T00:00:00Z')
  // Time passes on the page's clock, the device's and the steady one together (BUG-87).
  const installed = Date.now()
  await page.clock.install({ time: ends - 905 * 1000 })
  let left = 900
  const at = async (seconds: number) => {
    await page.clock.fastForward((left - seconds) * 1000)
    left = seconds
  }
  const [text, onBackground] = [page.getByTestId('countdown'), page.getByTestId('countdown-on-night')]
  // The server's clock, which the countdown follows, agrees with this device's.
  await page.route('**/api/lots*', (route) => {
    const now = new Date(ends - 905 * 1000 + Date.now() - installed).toISOString()
    return route.fulfill({ json: { now, lots: [], total: 0, page: 1, pages: 1 } })
  })
  await openParts(page, 1280, '/?ends=2030-01-01T00:00:00Z')
  // Half a second short of 15 minutes left, so the server's reading may be a little off either way.
  await page.clock.pauseAt(ends - 900_500)
  const ink = await text.evaluate((element) => getComputedStyle(element).color)
  await expect(text).toHaveText('15m 00s')
  await expect(text.locator('time')).toHaveCSS('color', ink)

  await at(899)
  await expect(text).toHaveText('14m 59s')
  await expect(text.locator('time')).toHaveCSS('color', 'rgb(196, 43, 16)')
  await expect(onBackground).toHaveText('14m 59s')
  await expect(onBackground.locator('time')).toHaveCSS('color', 'rgb(255, 138, 115)')
  await checkScreen(page)

  await at(898)
  await expect(text).toHaveText('14m 58s')
  await at(-3)
  await expect(text).toHaveText('0s')
})

test('a call that fails, or has no answer for 10 seconds, keeps what was typed', async ({ page }) => {
  test.setTimeout(60_000)
  await openParts(page)
  const typed = page.getByLabel('Typed value')
  const send = page.getByRole('button', { name: 'Send' })
  await typed.fill('$131,000')

  await page.route('**/api/me', (route) => route.abort())
  await send.click()
  await expect(page.getByRole('alert').filter({ hasText: failed })).toBeVisible()
  await expect(typed).toHaveValue('$131,000')

  let calls = 0
  await page.unroute('**/api/me')
  await page.route('**/api/me', () => void calls++) // Never answered.
  await page.reload()
  await page.waitForLoadState('networkidle')
  await typed.fill('$131,500')
  await send.click()
  await expect(send).toHaveAttribute('aria-busy', 'true')
  // Sending again while it waits sends nothing. Playwright itself would wait for the button.
  await send.click({ force: true })
  await typed.press('Enter')
  await expect(page.getByText(failed)).toHaveCount(0)
  await expect(page.getByRole('alert').filter({ hasText: failed })).toBeVisible({ timeout: 12_000 })
  await expect(typed).toHaveValue('$131,500')
  await expect(send).not.toHaveAttribute('aria-busy', 'true')
  expect(calls).toBe(1)
})

test('each field is tied to its label, hint and error, and its outline crosses none', async ({ page }) => {
  await openParts(page, 390)
  await expect(page.getByLabel('Field, with an error')).toHaveAttribute('aria-invalid', 'true')
  await expect(page.getByLabel('Field, with an error')).toHaveAccessibleDescription(
    'Enter a title of up to 80 characters.',
  )
  await expect(page.getByLabel('Field', { exact: true })).toHaveAccessibleDescription('A hint.')
  const crossed = await page.evaluate(() => {
    const crossed: string[] = []
    for (const field of document.querySelectorAll<HTMLElement>('input, select, textarea')) {
      field.focus()
      const { outlineOffset, outlineWidth } = getComputedStyle(field)
      const reach = field.matches(':focus-visible') ? parseFloat(outlineOffset) + parseFloat(outlineWidth) : 0
      const box = field.getBoundingClientRect()
      for (const other of field.parentElement!.children) {
        const { top, bottom } = other.getBoundingClientRect()
        if (other !== field && bottom > box.top - reach && top < box.bottom + reach) {
          crossed.push(other.textContent)
        }
      }
    }
    return crossed
  })
  expect(crossed).toEqual([])
})

test('every part is readable in light and dark, at every width', async ({ page }) => {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await openParts(page, width)
      await checkScreen(page)
    }
    await page.getByRole('button', { name: 'Open small dialog' }).click()
    await checkScreen(page)
  }
})

test('nothing moves when the device asks for less motion', async ({ page }) => {
  const moving = () => page.evaluate(() => document.getAnimations().length)
  await openParts(page)
  expect(await moving()).toBeGreaterThan(0)
  await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'dark' })
  await openParts(page)
  expect(await moving()).toBe(0)
  await page.getByRole('button', { name: 'Open small dialog' }).click()
  expect(await moving()).toBe(0)
  await checkScreen(page)
})

test('the app ships its own font', async ({ page }) => {
  await openParts(page)
  for (const role of ['heading', 'button', 'textbox'] as const) {
    await expect(page.getByRole(role).first()).toHaveCSS('font-family', /^"?geist/i)
  }
  expect(await page.evaluate(() => [...document.fonts].some(({ status }) => status === 'loaded'))).toBe(true)
})

test('an unknown address shows a not-found page with a link to the auctions', async ({ page }) => {
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 768, 390]) {
      await page.setViewportSize({ width, height: 800 })
      expect((await page.goto('/no-such-page'))?.status()).toBe(404)
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      await checkScreen(page)
    }
  }
  await page.getByRole('link', { name: 'See live auctions' }).click()
  await expect(page).toHaveURL('/')
  await checkScreen(page)
})

test('a page that finds nothing to show keeps one header', async ({ page }) => {
  expect((await page.goto('/lots/no-such-lot'))?.status()).toBe(404)
  await expect(page.getByRole('link', { name: 'See live auctions' })).toBeVisible()
  await expect(page.getByRole('banner')).toHaveCount(1)
})

test('the screen check finds each kind of problem', async ({ page }) => {
  await openParts(page, 390)
  await page.evaluate(() => {
    document.querySelector('main')!.innerHTML = `
      <button id="small">Small</button>
      <button id="nameless"></button>
      <p id="faint">Faint</p>
      <img id="unnamed">
      <div id="wide">Wide</div>`
    const style = (id: string, values: Partial<CSSStyleDeclaration>) =>
      Object.assign(document.getElementById(id)!.style, values)
    style('small', { width: '60px', height: '30px', padding: '0' })
    style('nameless', { width: '60px', height: '60px' })
    style('faint', { color: 'rgb(150, 150, 150)' })
    style('unnamed', { display: 'block', width: '60px', height: '60px' })
    style('wide', { width: '900px' })
  })
  const problems = await screenProblems(page)
  expect(problems).toHaveLength(5)
  for (const problem of ['sideways scroll', 'target of 60 by 30', 'id="nameless"', 'id="unnamed"', 'contrast of 2.']) {
    expect(problems.some((found) => found.includes(problem)), problem).toBe(true)
  }
})
