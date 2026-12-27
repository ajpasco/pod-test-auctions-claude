import { execFileSync } from 'node:child_process'
import { expect, type Locator, type Page, test } from '@playwright/test'
import { checkScreen } from './support/screen-check.ts'
import { loadSampleData, signIn } from './support/session.ts'

// STR-69: the header as the founder drew it (REQ-29, docs/mockup.html #b-browse and #b-menu).
const shots = new URL('../../.pod/screenshots/STR-69/', import.meta.url).pathname

const header = (page: Page) => page.getByRole('banner')
const logo = (page: Page) => header(page).getByRole('link', { name: 'Lotline', exact: true })
const nav = (page: Page) => header(page).getByRole('navigation', { name: 'Main' })
const searchField = (page: Page) => header(page).getByRole('searchbox')
const searchForm = (page: Page) => header(page).getByRole('search')
const searchIcon = (page: Page) => header(page).getByRole('button', { name: 'Search', exact: true })
const account = (page: Page) => header(page).getByRole('button', { name: /^Profile menu/ })
const menuButton = (page: Page) => header(page).getByRole('button', { name: 'Menu', exact: true })
const menu = (page: Page) => page.getByRole('navigation', { name: 'Menu' })

const box = async (where: Locator) => (await where.boundingBox())!

/** The box of an element's own words, leaving out an icon beside them. */
const wordsBox = (where: Locator) =>
  where.evaluate((element) => {
    const range = document.createRange()
    const words = [...element.childNodes].find((node) => node.nodeType === Node.TEXT_NODE && node.textContent!.trim())!
    range.selectNodeContents(words)
    const { x, y, width, height } = range.getBoundingClientRect()
    return { x, y, width, height }
  })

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

const style = (where: Locator, property: string) =>
  where.evaluate((element, name) => getComputedStyle(element).getPropertyValue(name), property)

async function open(page: Page, width: number, path = '/') {
  await page.setViewportSize({ width, height: 800 })
  await page.goto(path)
  await page.waitForLoadState('networkidle')
}

/** The mark is a drawing before the name, shown, and its words are about 28 pixels and bold. */
async function expectLogo(page: Page, link: Locator, size: number) {
  const mark = link.locator('svg').first()
  await expect(mark).toBeVisible()
  await expect(mark).toHaveAttribute('aria-hidden', 'true')
  const [drawn, words] = [await box(mark), await wordsBox(link)]
  expect(drawn.x + drawn.width).toBeLessThanOrEqual(words.x)
  expect(drawn.width).toBeGreaterThan(20)
  expect(parseFloat(await style(link, 'font-size'))).toBeCloseTo(size, 0)
  expect(Number(await style(link, 'font-weight'))).toBeGreaterThanOrEqual(700)
  // The mark is the brand's red.
  const fill = await mark.evaluate((svg) => getComputedStyle(svg.querySelector('path')!).fill)
  expect(fill).toBe(await token(page, '--brand'))
}

test.beforeAll(() => {
  loadSampleData()
  execFileSync('../bin/sample-admin')
})

test('at 1,200 pixels the logo is about 28 pixels, Auctions comes first and search is up to 360 wide', async ({ page }) => {
  await open(page, 1200)
  await expectLogo(page, logo(page), 28)
  await expect(nav(page).getByRole('link').first()).toHaveText('Auctions')
  await expect(nav(page).getByRole('link', { name: 'Auctions' })).toHaveAttribute('href', '/')
  // A visitor's short navigation leaves room for the widest search.
  const field = await box(searchForm(page))
  expect(field.width).toBeCloseTo(360, 0)
  // It sits after the navigation, against the icons at the end.
  const [links, signInButton] = [await box(nav(page)), await box(header(page).getByRole('link', { name: 'Sign in' }))]
  expect(field.x).toBeGreaterThanOrEqual(links.x + links.width)
  expect(signInButton.x - (field.x + field.width)).toBeCloseTo(8, 0)
  await checkScreen(page)
})

test('from 961 pixels search fills the space between the navigation and the icons', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const width of [1440, 1200, 961]) {
    await open(page, width)
    const [field, links, person] = [await box(searchForm(page)), await box(nav(page)), await box(account(page))]
    expect(field.width, `at ${width}`).toBeLessThanOrEqual(360.5)
    expect(field.x, `at ${width}`).toBeGreaterThanOrEqual(links.x + links.width)
    // Against the icons, of which the bell comes first (REQ-23 AC1); where it is narrower than 360 it takes
    // all the room the navigation leaves.
    const ring = await box(header(page).getByRole('button', { name: /^Notifications/ }))
    expect(ring.x - (field.x + field.width), `at ${width}`).toBeLessThanOrEqual(9)
    expect(ring.x + ring.width, `at ${width}`).toBeLessThanOrEqual(person.x)
    if (field.width < 359.5) expect(field.x - (links.x + links.width), `at ${width}`).toBeLessThanOrEqual(9)
    await checkScreen(page)
  }
})

test('at 390 pixels the logo still shows, and the search icon opens the field with the cursor in it', async ({ page }) => {
  await open(page, 390)
  await expectLogo(page, logo(page), 22)
  await expect(logo(page)).toHaveText('Lotline')
  await expect(searchField(page)).toBeHidden()
  await searchIcon(page).click()
  await expect(searchField(page)).toBeVisible()
  await expect(searchField(page)).toBeFocused()
  await checkScreen(page)
})

test('a screen reader hears "Lotline" on the logo and nothing of the search hint', async ({ page }) => {
  await open(page, 1200)
  await expect(logo(page)).toHaveAccessibleName('Lotline')
  const hint = searchForm(page).locator('kbd')
  await expect(hint).toBeVisible()
  await expect(hint).toHaveText('/')
  await expect(hint).toHaveAttribute('aria-hidden', 'true')
  // The hint sits at the field's right.
  const [field, shown] = [await box(searchField(page)), await box(hint)]
  expect(shown.x).toBeGreaterThan(field.x + field.width / 2)
  await expect(searchField(page)).toHaveAccessibleName('Search auctions')
})

test("the current page's red underline sits on the header's bottom rule", async ({ page }) => {
  for (const path of ['/', '/verify']) {
    await open(page, 1200, path)
    const current = nav(page).locator('[aria-current="page"]')
    await expect(current).toHaveCount(1)
    const [link, top] = [await box(current), await box(header(page))]
    // The header's rule is its last pixel; the link ends right on it.
    expect(link.y + link.height, path).toBeCloseTo(top.y + top.height - 1, 0)
    const brand = await token(page, '--brand')
    const underline = await current.evaluate((element) => {
      const { boxShadow, borderBottomColor, borderBottomWidth, borderBottomStyle } = getComputedStyle(element)
      return { boxShadow, border: borderBottomStyle === 'solid' && borderBottomWidth === '2px' ? borderBottomColor : '' }
    })
    const shadowRed = underline.boxShadow.includes(brand) && /inset/.test(underline.boxShadow) && /-2px/.test(underline.boxShadow)
    expect(shadowRed || underline.border === brand, path).toBe(true)
  }
})

test('Verify a bid has the shield before its name, in the header and the menu', async ({ page }) => {
  await open(page, 1200)
  const verify = nav(page).getByRole('link', { name: 'Verify a bid' })
  for (const link of [verify]) {
    await expect(link).toHaveAccessibleName('Verify a bid')
    const shield = link.locator('svg')
    await expect(shield).toHaveCount(1)
    await expect(shield).toHaveAttribute('aria-hidden', 'true')
    expect((await box(shield)).x + (await box(shield)).width).toBeLessThanOrEqual((await wordsBox(link)).x)
  }
  // No other entry has an icon.
  await expect(nav(page).locator('a:not([href="/verify"]) svg')).toHaveCount(0)
  await open(page, 390)
  await menuButton(page).click()
  const inMenu = menu(page).getByRole('link', { name: 'Verify a bid' })
  await expect(inMenu).toHaveAccessibleName('Verify a bid')
  await expect(inMenu.locator('svg')).toHaveCount(1)
  expect((await box(inMenu.locator('svg'))).x + 18).toBeLessThanOrEqual((await wordsBox(inMenu)).x)
  await expect(menu(page).getByRole('link').first()).toHaveText('Auctions')
  await checkScreen(page)
})

test('Sell is in the navigation for a signed-in user only', async ({ page, context, baseURL }) => {
  await open(page, 1200)
  await expect(nav(page).getByRole('link')).toHaveText(['Auctions', 'Verify a bid'])
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, 1200)
  await expect(nav(page).getByRole('link')).toHaveText(['Auctions', 'Watchlist', 'My bids', 'Verify a bid', 'Sell'])
})

test('pressing "/" on the page puts the cursor in search', async ({ page }) => {
  await open(page, 1200)
  await page.locator('body').click({ position: { x: 600, y: 400 } })
  await page.keyboard.press('/')
  await expect(searchField(page)).toBeFocused()
  // The key moved the cursor and typed nothing.
  await expect(searchField(page)).toHaveValue('')
  // On a phone it opens the field first.
  await open(page, 390)
  await page.keyboard.press('/')
  await expect(searchField(page)).toBeVisible()
  await expect(searchField(page)).toBeFocused()
  await expect(searchField(page)).toHaveValue('')
})

test('"/" in a text field, or with Ctrl, Cmd or Alt held, moves nothing', async ({ page }) => {
  await open(page, 1200)
  await page.getByRole('button', { name: 'Filters' }).click()
  const lowest = page.getByLabel('Lowest price')
  await lowest.focus()
  await page.keyboard.press('/')
  await expect(lowest).toBeFocused()
  // The search field itself takes the character too.
  await searchField(page).fill('a')
  await page.keyboard.press('/')
  await expect(searchField(page)).toHaveValue('a/')

  const first = nav(page).getByRole('link', { name: 'Auctions' })
  for (const key of ['Control+/', 'Meta+/', 'Alt+/']) {
    await first.focus()
    await page.keyboard.press(key)
    await expect(first, key).toBeFocused()
  }
})

test('the account button shows the initials and a down arrow, in a 44-pixel target', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const width of [1200, 390]) {
    await open(page, width)
    await expect(account(page)).toHaveAccessibleName('Profile menu, Priya Raman')
    const initials = account(page).getByText('PR', { exact: true })
    await expect(initials).toBeVisible()
    const arrow = account(page).locator('svg')
    await expect(arrow).toHaveCount(1)
    await expect(arrow).toBeVisible()
    await expect(arrow).toHaveAttribute('aria-hidden', 'true')
    const [letters, drawn, target] = [await box(initials), await box(arrow), await box(account(page))]
    expect(drawn.x, `at ${width}`).toBeGreaterThanOrEqual(letters.x + letters.width - 0.5)
    expect(target.height, `at ${width}`).toBeGreaterThanOrEqual(44)
    expect(target.width, `at ${width}`).toBeGreaterThanOrEqual(44)
    // The initials keep their dark circle.
    expect(letters.width).toBeCloseTo(44, 0)
    await account(page).click()
    await expect(menu(page)).toBeVisible()
    await page.keyboard.press('Escape')
    await checkScreen(page)
  }
})

test('an admin page has the same logo', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'admin@example.com')
  for (const [width, size] of [[1200, 28], [390, 22]] as const) {
    await open(page, width, '/admin/invites')
    const adminLogo = header(page).getByRole('link', { name: 'Lotline admin' })
    await expectLogo(page, adminLogo, size)
    await checkScreen(page)
  }
})

test('in the dark setting every new colour comes from the tokens', async ({ page, context, baseURL }) => {
  await page.emulateMedia({ colorScheme: 'dark' })
  await open(page, 1200)
  const hint = searchForm(page).locator('kbd')
  expect(await style(hint, 'color')).toBe(await token(page, '--muted'))
  expect(await style(hint, 'border-top-color')).toBe(await token(page, '--line'))
  expect(await style(hint, 'background-color')).toBe(await token(page, '--bg'))
  expect(await style(searchForm(page), 'background-color')).toBe(await token(page, '--soft'))
  await expectLogo(page, logo(page), 28)
  await checkScreen(page)
  await signIn(context, baseURL!, 'priya@example.com')
  await open(page, 1200)
  expect(await style(account(page).locator('svg'), 'color')).toBe(await token(page, '--text'))
  await checkScreen(page)
})

test('the header as drawn, light and dark, at 1,280 and 390 pixels', async ({ page, context, baseURL }) => {
  await signIn(context, baseURL!, 'priya@example.com')
  for (const colorScheme of ['light', 'dark'] as const) {
    await page.emulateMedia({ colorScheme })
    for (const width of [1280, 390]) {
      await open(page, width)
      await checkScreen(page)
      const name = colorScheme === 'light' ? `after-${width}` : `after-${width}-dark`
      await page.screenshot({ path: `${shots}${name}.png` })
    }
  }
  await open(page, 390)
  await menuButton(page).click()
  await page.screenshot({ path: `${shots}after-menu-390.png` })
  await page.keyboard.press('Escape')
  await page.setViewportSize({ width: 390, height: 800 })
  await searchIcon(page).click()
  await page.screenshot({ path: `${shots}after-search-open-390.png` })
})
