import { expect, test } from '@playwright/test'
import { loadSampleData, signIn } from './support/session.ts'

for (const width of [1280, 390]) {
  test(`the start page shows Lotline at ${width}`, async ({ page }) => {
    const problems: string[] = []
    page.on('console', (message) => {
      if (message.type() === 'error' || message.type() === 'warning') problems.push(message.text())
    })
    page.on('pageerror', (error) => problems.push(error.message))
    await page.setViewportSize({ width, height: 800 })

    const response = await page.goto('/')
    expect(response?.status()).toBe(200)
    await expect(page.getByRole('link', { name: 'Lotline' })).toBeVisible()
    await page.waitForLoadState('networkidle')

    const { content, visible } = await page.evaluate(() => ({
      content: document.documentElement.scrollWidth,
      visible: document.documentElement.clientWidth,
    }))
    expect(content).toBeLessThanOrEqual(visible)
    expect(problems).toEqual([])
  })
}

test('each account sees only its own name', async ({ browser, baseURL }) => {
  loadSampleData()
  const people = [
    ['priya@example.com', 'Priya Raman'],
    ['theo@example.com', 'Theo Lindqvist'],
  ]
  for (const [email, name] of people) {
    const context = await browser.newContext({ baseURL })
    await signIn(context, baseURL!, email)
    const page = await context.newPage()
    await page.goto('/')
    await expect(page.getByText(name)).toBeVisible()
    for (const [, other] of people) {
      if (other !== name) await expect(page.getByText(other)).toHaveCount(0)
    }
    // The same call through the front end's own address, as a browser makes it.
    const me = await page.evaluate(async () => (await fetch('/api/me')).json())
    expect(me).toEqual({ display_name: name })
    await context.close()
  }
})

test('with no session no name is shown and the API refuses', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Priya Raman')).toHaveCount(0)
  const answer = await page.evaluate(async () => {
    const response = await fetch('/api/me')
    return { status: response.status, body: await response.json() }
  })
  expect(answer).toEqual({
    status: 401,
    body: { code: 'not_signed_in', message: 'Sign in to continue.' },
  })
})

test('every page has the security headers, with a nonce of its own', async ({ request }) => {
  const nonces = new Set<string>()
  for (let time = 0; time < 2; time++) {
    const response = await request.get('/')
    const headers = response.headers()
    const nonce = /script-src [^;]*'nonce-([^']+)'/.exec(headers['content-security-policy'])?.[1]
    expect(nonce).toBeTruthy()
    nonces.add(nonce!)
    const scripts = (await response.text()).match(/<script[^>]*>/g) ?? []
    expect(scripts.length).toBeGreaterThan(0)
    for (const script of scripts) expect(script).toContain(`nonce="${nonce}"`)
    expect(headers['content-security-policy']).not.toContain('unsafe-')
    expect(headers['strict-transport-security']).toMatch(/max-age=\d{8}/)
    expect(headers['x-content-type-options']).toBe('nosniff')
    expect(headers['referrer-policy']).toBe('strict-origin')
    expect(headers['x-powered-by']).toBeUndefined()
  }
  expect(nonces.size).toBe(2)
})

test('both apps report the release commit', async ({ request }) => {
  const commit = { commit: process.env.RELEASE_COMMIT }
  expect(await (await request.get('/version')).json()).toEqual(commit)
  expect(await (await request.get(`http://127.0.0.1:${process.env.API_PORT}/version`)).json()).toEqual(commit)
  expect((await request.get('/healthz')).status()).toBe(200)
})
