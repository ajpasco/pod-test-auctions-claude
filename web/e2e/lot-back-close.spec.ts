import { expect, type BrowserContext, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// STR-85, BUG-91: Close and Escape on a lot opened in its own tab, or reached again with the
// browser's Back, always close it. They go back only when there is an earlier page in this tab,
// and otherwise open the start page (REQ-14 AC4, AC5).

const leica = 'Leica M6 Classic'

const lot = (page: Page) => page.getByRole('dialog', { name: leica })
const card = (page: Page) => page.getByRole('main').getByRole('link', { name: leica, exact: true })
const catalogHeading = (page: Page) => page.getByRole('heading', { level: 1 })

/** Opens the Leica's card in a new tab, as a middle or Ctrl click does, and returns that tab. */
async function openInNewTab(context: BrowserContext, page: Page) {
  await page.goto('/')
  await expect(card(page)).toBeVisible()
  const [tab] = await Promise.all([context.waitForEvent('page'), card(page).click({ modifiers: ['ControlOrMeta'] })])
  await tab.waitForLoadState()
  await expect(tab).toHaveURL(/\/lots\/1268$/)
  await expect(lot(tab)).toBeVisible()
  return tab
}

/** The lot is gone and the start page shows, at its own address. */
async function onStartPage(tab: Page) {
  await expect(lot(tab)).toHaveCount(0)
  await expect(tab).toHaveURL(/\/$/)
  await expect(catalogHeading(tab)).toBeVisible()
}

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

test('a lot opened in a new tab closes, and closes again after Back', async ({ context, page }) => {
  const tab = await openInNewTab(context, page)
  // Nothing earlier in this tab: Close opens the start page.
  await lot(tab).getByRole('button', { name: 'Close' }).click()
  await onStartPage(tab)

  // Back shows the lot again, and Close still closes it.
  await tab.goBack()
  await expect(tab).toHaveURL(/\/lots\/1268$/)
  await expect(lot(tab)).toBeVisible()
  await lot(tab).getByRole('button', { name: 'Close' }).click()
  await onStartPage(tab)
})

test('a lot opened in a new tab and reached again with Back closes with Escape', async ({ context, page }) => {
  const tab = await openInNewTab(context, page)
  await lot(tab).getByRole('button', { name: 'Close' }).click()
  await onStartPage(tab)

  await tab.goBack()
  await expect(lot(tab)).toBeVisible()
  await lot(tab).getByRole('heading', { name: leica }).click()
  await tab.keyboard.press('Escape')
  await onStartPage(tab)
})

test('Sign in on a lot opened in a new tab, then Back, then Close closes the lot', async ({ context, page }) => {
  const tab = await openInNewTab(context, page)
  await lot(tab).getByRole('link', { name: 'Sign in', exact: true }).click()
  await expect(tab).toHaveURL(/\/sign-in/)
  await expect(tab.getByRole('textbox', { name: 'Email' })).toBeVisible()

  await tab.goBack()
  await expect(tab).toHaveURL(/\/lots\/1268$/)
  await expect(lot(tab)).toBeVisible()
  await lot(tab).getByRole('button', { name: 'Close' }).click()
  await onStartPage(tab)
})

test('a lot opened from the catalog closes back to the catalog where it was', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.goto('/')
  await card(page).scrollIntoViewIfNeeded()
  const scrolled = await page.evaluate(() => scrollY)
  expect(scrolled).toBeGreaterThan(0)
  const before = await page.evaluate(() => history.length)

  await card(page).click()
  await expect(lot(page)).toBeVisible()
  await expect(page).toHaveURL(/\/lots\/1268$/)
  await lot(page).getByRole('button', { name: 'Close' }).click()
  await expect(lot(page)).toHaveCount(0)
  await expect(page).toHaveURL(/\/$/)
  // Back, not a new page: the catalog is where it was, and no entry was added.
  expect(await page.evaluate(() => scrollY)).toBe(scrolled)
  expect(await page.evaluate(() => history.length)).toBe(before + 1)
})

test.describe('without the Navigation API, as in older Safari and Firefox', () => {
  test.beforeEach(async ({ context }) => {
    // Every tab of the context starts without it, so Close relies on its own record of the tab.
    await context.addInitScript(() => {
      delete (Window.prototype as { navigation?: unknown }).navigation
      delete (window as { navigation?: unknown }).navigation
    })
  })

  test('a lot opened in a new tab closes with Close and Escape, before and after Back', async ({ context, page }) => {
    const tab = await openInNewTab(context, page)
    expect(await tab.evaluate(() => 'navigation' in window)).toBe(false)
    await lot(tab).getByRole('button', { name: 'Close' }).click()
    await onStartPage(tab)

    await tab.goBack()
    await expect(tab).toHaveURL(/\/lots\/1268$/)
    await expect(lot(tab)).toBeVisible()
    await lot(tab).getByRole('button', { name: 'Close' }).click()
    await onStartPage(tab)

    await tab.goBack()
    await expect(lot(tab)).toBeVisible()
    await lot(tab).getByRole('heading', { name: leica }).click()
    await tab.keyboard.press('Escape')
    await onStartPage(tab)
  })

  test('Sign in on a lot opened in a new tab, then Back, then Close closes the lot', async ({ context, page }) => {
    const tab = await openInNewTab(context, page)
    await lot(tab).getByRole('link', { name: 'Sign in', exact: true }).click()
    await expect(tab.getByRole('textbox', { name: 'Email' })).toBeVisible()

    await tab.goBack()
    await expect(tab).toHaveURL(/\/lots\/1268$/)
    await expect(lot(tab)).toBeVisible()
    await lot(tab).getByRole('button', { name: 'Close' }).click()
    await onStartPage(tab)
  })

  test('a lot opened from the catalog still closes back to the catalog', async ({ page }) => {
    await page.goto('/')
    await expect(card(page)).toBeVisible()
    const before = await page.evaluate(() => history.length)
    await card(page).click()
    await expect(lot(page)).toBeVisible()
    await lot(page).getByRole('button', { name: 'Close' }).click()
    await expect(lot(page)).toHaveCount(0)
    await expect(page).toHaveURL(/\/$/)
    expect(await page.evaluate(() => history.length)).toBe(before + 1)
  })
})
