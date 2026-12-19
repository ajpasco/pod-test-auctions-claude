import { expect, test } from '@playwright/test'
import { FrontEnd, port } from './support/front-end.ts'

const required = ['APP_HOST', 'API_HOST', 'API_INTERNAL_URL', 'SENTRY_DSN_WEB', 'RELEASE_COMMIT']

for (const name of required) {
  test(`the front end refuses to start without ${name}`, async () => {
    const frontEnd = new FrontEnd(port(3), { APP_ENV: undefined, [name]: undefined })
    const code = await frontEnd.exitCode()
    await frontEnd.stop()
    expect(code).toBeGreaterThan(0)
    expect(frontEnd.output).toContain(name)
    for (const other of required) {
      if (other !== name) expect(frontEnd.output).not.toContain(process.env[other])
    }
  })
}
