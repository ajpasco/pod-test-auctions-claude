#!/usr/bin/env node
// Opens a lot page in headless Chromium, chooses **Verify result**, then **View bid log**, and
// prints as JSON what they show: the result's name, alert and text, and the bid log's alert and
// marked entries. Uses web/'s Playwright and the Chromium that bin/setup installs.
//
//   node proof/support/page-check.mjs <front end address> <lot number> <title>

import { createRequire } from 'node:module'

const [web, lot, title] = process.argv.slice(2)
if (!web || !lot || !title) {
  console.error('usage: node proof/support/page-check.mjs <front end address> <lot> <title>')
  process.exit(2)
}

const require = createRequire(new URL('../../web/package.json', import.meta.url))
const { chromium } = require('@playwright/test')

const browser = await chromium.launch()
try {
  const page = await browser.newPage()
  await page.goto(`${web}/lots/${lot}`)
  await page.waitForLoadState('networkidle')
  await page.getByRole('dialog', { name: title }).getByRole('button', { name: 'Verify result' }).click()
  const dialog = page.getByRole('dialog', { name: /Result verified|Check failed/ })
  await dialog.waitFor({ timeout: 30_000 })
  const alert = dialog.getByRole('alert')
  const shown = {
    name: (await dialog.getAttribute('aria-label')) ?? (await dialog.getByRole('heading').first().innerText()),
    alert: (await alert.count()) ? (await alert.first().innerText()).trim() : null,
    text: (await dialog.innerText()).trim(),
  }
  await dialog.getByRole('button', { name: 'View bid log' }).click()
  const log = page.getByRole('dialog', { name: 'Bid log' })
  await log.waitFor({ timeout: 30_000 })
  const entries = log.getByRole('list', { name: 'Bid log' }).getByRole('listitem')
  await entries.first().waitFor({ timeout: 30_000 })
  // Every page of entries, so a mark on an earlier one shows too.
  const more = log.getByRole('button', { name: 'Show earlier bids' })
  while (await more.isVisible()) {
    const count = await entries.count()
    await more.click()
    // The button goes once the last page is here, so look again only after a page arrives.
    for (let waited = 0; (await entries.count()) === count; waited += 100) {
      if (waited > 30_000) throw new Error('The earlier bids did not arrive.')
      await page.waitForTimeout(100)
    }
  }
  const logAlert = log.getByRole('alert')
  shown.logAlert = (await logAlert.count()) ? (await logAlert.first().innerText()).trim() : null
  shown.marked = (await entries.and(log.locator('[data-marked]')).allInnerTexts()).map((t) =>
    t.replace(/\s+/g, ' ').trim(),
  )
  console.log(JSON.stringify(shown, null, 2))
} finally {
  await browser.close()
}
