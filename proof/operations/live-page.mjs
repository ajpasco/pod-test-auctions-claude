#!/usr/bin/env node
// Keeps a lot page open in headless Chromium while the app is deployed, as a person watching it
// would. It notes each time the page shows "Reconnecting". Once the file <signal> holds a price,
// such as $1,234, it waits up to 30 seconds for the lot's dialog to show it, with no reload, and
// prints as JSON what it saw. Uses web/'s Playwright and the Chromium that bin/setup installs.
//
//   node proof/operations/live-page.mjs <front end address> <lot number> <title> <signal>

import { readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'

const [web, lot, title, signal] = process.argv.slice(2)
if (!web || !lot || !title || !signal) {
  console.error('usage: node proof/operations/live-page.mjs <front end address> <lot> <title> <signal>')
  process.exit(2)
}

const require = createRequire(new URL('../../web/package.json', import.meta.url))
const { chromium } = require('@playwright/test')

const started = Date.now()
const seconds = () => Math.round((Date.now() - started) / 100) / 10
const browser = await chromium.launch()
const seen = { reconnecting: [], shows: false, reloaded: false, errors: [] }
try {
  const page = await browser.newPage()
  page.on('pageerror', (error) => seen.errors.push(`${seconds()}s: ${error.message}`))
  await page.goto(`${web}/lots/${lot}`)
  await page.waitForLoadState('networkidle')
  const dialog = page.getByRole('dialog', { name: title })
  await dialog.waitFor({ timeout: 30_000 })
  // Gone if the page reloads.
  await page.evaluate(() => {
    window.proofMark = true
  })
  let price = ''
  let showing = false
  for (;;) {
    const body = await page.locator('body').innerText().catch(() => '')
    const now = body.includes('Reconnecting')
    if (now && !showing) seen.reconnecting.push(seconds())
    showing = now
    if (!price) price = (await readFile(signal, 'utf8').catch(() => '')).trim()
    if (price) {
      const text = await dialog.innerText().catch(() => '')
      if (text.includes(price)) {
        seen.shows = true
        break
      }
      if (seen.waitedFrom && Date.now() - seen.waitedFrom > 30_000) break
      seen.waitedFrom ??= Date.now()
    }
    await page.waitForTimeout(200)
  }
  seen.reloaded = !(await page.evaluate(() => window.proofMark === true).catch(() => false))
  seen.price = price
  seen.text = (await dialog.innerText().catch(() => '')).replace(/\s+/g, ' ').slice(0, 400)
  delete seen.waitedFrom
} finally {
  await browser.close()
}
console.log(JSON.stringify(seen))
