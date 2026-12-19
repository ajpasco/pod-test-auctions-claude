import { expect, test } from '@playwright/test'
import { FakeSentry, FrontEnd, port } from './support/front-end.ts'

const secrets = {
  cookie: 'ck-7d21f0',
  password: 'pw-correct-horse',
  maximum: '987654321',
  token: 'lt-3f9c1e',
}

test('an error on the server or in the browser carries no private value', async ({ browser }) => {
  const sentry = new FakeSentry()
  // Nothing answers at port 1, so the page cannot read the account and fails for real.
  const frontEnd = new FrontEnd(port(3), {
    SENTRY_DSN_WEB: await sentry.start(),
    API_INTERNAL_URL: 'http://127.0.0.1:1',
  })
  try {
    await frontEnd.ready()
    const address = `${frontEnd.url}/?token=${secrets.token}`
    const context = await browser.newContext()
    await context.addCookies([{ name: 'lotline_session', value: secrets.cookie, url: frontEnd.url }])
    const page = await context.newPage()

    expect((await page.goto(address))?.status()).toBe(500)
    await expect.poll(() => sentry.events().length).toBeGreaterThan(0)
    const fromServer = sentry.events().length

    await page.evaluate(
      async ({ password, maximum, token }) => {
        const body = JSON.stringify({ password, maximum, token })
        await fetch(`/api/me?token=${token}`, { method: 'POST', body }).catch(() => null)
        setTimeout(() => {
          throw new Error('failed on purpose in the browser')
        })
      },
      secrets,
    )
    await expect.poll(() => sentry.received).toContain('failed on purpose in the browser')
    expect(sentry.events().length).toBeGreaterThan(fromServer)
    await context.close()
  } finally {
    await frontEnd.stop()
    sentry.stop()
  }

  for (const [what, value] of Object.entries(secrets)) {
    expect(sentry.received, `the ${what} is in a Sentry event`).not.toContain(value)
    expect(frontEnd.output, `the ${what} is in the logs`).not.toContain(value)
  }
  const errors = frontEnd.output
    .split('\n')
    .filter((line) => line.startsWith('{'))
    .map((line) => JSON.parse(line))
    .filter((entry) => entry.level === 'error')
  expect(errors.some((entry) => entry.request_id && entry.path === '/')).toBe(true)
})
