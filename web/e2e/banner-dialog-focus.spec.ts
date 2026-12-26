import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// BUG-293: the banner's light focus outline (BUG-211) is for the banner's own controls. The "Sign in
// to watch" dialog its heart opens keeps the page's outline, --text, so it shows on the dialog's
// --bg in the light setting as in the dark. The sample's featured lot is the Porsche.
const porsche = '1989 Porsche 911 Turbo'
const shots = new URL('../../.pod/screenshots/BUG-293/', import.meta.url).pathname

const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })

const style = (where: Locator, property: string) =>
  where.evaluate((element, name) => getComputedStyle(element).getPropertyValue(name), property)

/** A colour token from styles/tokens.css, as the browser computes it in the current setting. */
const token = (page: Page, name: string) =>
  page.evaluate((variable) => {
    const probe = document.createElement('span')
    probe.style.color = `var(${variable})`
    document.body.append(probe)
    const colour = getComputedStyle(probe).color
    probe.remove()
    return colour
  }, name)

async function tabTo(page: Page, control: Locator, name: string) {
  let presses = 0
  while (!(await control.evaluate((element) => element === document.activeElement))) {
    await page.keyboard.press('Tab')
    presses += 1
    expect(presses, `${name} reached by Tab`).toBeLessThan(60)
  }
}

async function expectOutline(control: Locator, colour: string, name: string) {
  expect(await control.evaluate((element) => element.matches(':focus-visible')), name).toBe(true)
  expect(await style(control, 'outline-style'), name).toBe('solid')
  expect(parseFloat(await style(control, 'outline-width')), name).toBeGreaterThanOrEqual(2)
  expect(await style(control, 'outline-color'), name).toBe(colour)
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test("the banner heart's sign-in dialog shows its focus outline, while the banner's own stays light", async ({
  page,
}) => {
  for (const width of [1280, 390]) {
    for (const colorScheme of ['light', 'dark'] as const) {
      const where = `${width} ${colorScheme}`
      await page.setViewportSize({ width, height: 900 })
      await page.emulateMedia({ colorScheme })
      await page.goto('/')
      await page.waitForLoadState('networkidle')
      await expect(banner(page).getByRole('heading', { name: porsche })).toBeVisible()
      const [text, background, light] = [
        await token(page, '--text'),
        await token(page, '--bg'),
        await token(page, '--on-night'),
      ]

      // The banner's own controls, as BUG-211 left them.
      const view = banner(page).getByRole('link', { name: 'View auction' })
      await tabTo(page, view, `${where}: View auction`)
      await expectOutline(view, light, `${where}: View auction`)
      const heart = banner(page).getByRole('button', { name: `Watch ${porsche}` })
      await tabTo(page, heart, `${where}: heart`)
      await expectOutline(heart, light, `${where}: heart`)

      await page.keyboard.press('Enter')
      const ask = page.getByRole('dialog', { name: 'Sign in to watch' })
      await expect(ask).toBeVisible()
      const close = ask.getByRole('button', { name: 'Close' })
      await expect(close).toBeFocused()
      await expectOutline(close, text, `${where}: Close`)
      expect(await style(close, 'outline-color'), `${where}: Close`).not.toBe(background)
      await page.screenshot({ path: `${shots}after-dialog-close-${colorScheme}-${width}.png` })

      await page.keyboard.press('Tab')
      const signIn = ask.getByRole('link', { name: 'Sign in' })
      await expect(signIn).toBeFocused()
      await expectOutline(signIn, text, `${where}: Sign in`)
      expect(await style(signIn, 'outline-color'), `${where}: Sign in`).not.toBe(background)
      await page.screenshot({ path: `${shots}after-dialog-sign-in-${colorScheme}-${width}.png` })

      // Closed, focus goes back to the heart, still light.
      await page.keyboard.press('Escape')
      await expect(ask).toHaveCount(0)
      await expect(heart).toBeFocused()
      await expectOutline(heart, light, `${where}: heart after the dialog`)
      const next = banner(page).getByRole('button', { name: 'Next featured auction' })
      await tabTo(page, next, `${where}: next`)
      await expectOutline(next, light, `${where}: next`)
    }
  }
})
