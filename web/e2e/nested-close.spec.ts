import { expect, type Locator, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// BUG-367: a small dialog opened from a lot, such as the Bid log or the verified result, puts its
// Close where the mockup's `.dlg .x` draws it, 16 pixels from its top and right, at every width.
// The lot's own Close keeps its place: 16 pixels in above 740, and on the photo as far in as the
// heart below (BUG-286).
const porsche = '1989 Porsche 911 Turbo'
const technics = 'Technics SL-1200 MK2'
const shots = new URL('../../.pod/screenshots/BUG-367/', import.meta.url).pathname

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
})

const close = (dialog: Locator) => dialog.getByRole('button', { name: 'Close', exact: true }).first()

/** How far a dialog's Close sits from the dialog's top and right edges. */
async function closeInset(dialog: Locator) {
  const outer = (await dialog.boundingBox())!
  const button = (await close(dialog).boundingBox())!
  return { top: button.y - outer.y, right: outer.x + outer.width - (button.x + button.width) }
}

async function open(page: Page, lot: number, width: number, height: number) {
  await page.setViewportSize({ width, height })
  await page.goto(`/lots/${lot}`)
  await page.waitForLoadState('networkidle')
}

/** Where the lot's own Close sits at this width: in the photo's corner, as far in as the heart. */
const lotInset = (width: number) => (width > 740 ? 16 : width > 670 ? 32 : 24)

for (const [width, height] of [
  [390, 700],
  [1280, 600],
]) {
  test(`at ${width} by ${height} the Bid log opened from the lot puts Close 16 pixels in`, async ({ page }) => {
    await open(page, 1308, width, height)
    const lot = page.getByRole('dialog', { name: porsche })
    const before = await closeInset(lot)
    expect(before.top).toBeCloseTo(lotInset(width), 0)
    expect(before.right).toBeCloseTo(lotInset(width), 0)

    await lot.getByRole('button', { name: '47 bids' }).click()
    const log = page.getByRole('dialog', { name: 'Bid log' })
    await expect(log).toBeVisible()
    const inset = await closeInset(log)
    expect(inset.top, 'top').toBeCloseTo(16, 0)
    expect(inset.right, 'right').toBeCloseTo(16, 0)
    await page.screenshot({ path: `${shots}after-bid-log-${width}x${height}.png` })

    await close(log).click()
    await expect(log).toHaveCount(0)
    expect(await closeInset(lot)).toEqual(before)
  })

  test(`at ${width} by ${height} the verified result opened from the lot puts Close 16 pixels in`, async ({
    page,
  }) => {
    await open(page, 1254, width, height)
    const lot = page.getByRole('dialog', { name: technics })
    const before = await closeInset(lot)
    expect(before.top).toBeCloseTo(lotInset(width), 0)
    expect(before.right).toBeCloseTo(lotInset(width), 0)

    await lot.getByRole('button', { name: 'Verify result' }).click()
    const result = page.getByRole('dialog', { name: 'Result verified' })
    await expect(result).toBeVisible()
    const inset = await closeInset(result)
    expect(inset.top, 'top').toBeCloseTo(16, 0)
    expect(inset.right, 'right').toBeCloseTo(16, 0)
    await page.screenshot({ path: `${shots}after-verify-result-${width}x${height}.png` })

    await close(result).click()
    await expect(result).toHaveCount(0)
    expect(await closeInset(lot)).toEqual(before)
  })
}
