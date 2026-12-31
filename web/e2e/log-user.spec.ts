import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { expect, test } from '@playwright/test'
import { FrontEnd, port } from './support/front-end.ts'

// STR-87 (BUG-195): the front end's server logs the signed-in user's ID, the one the API names in
// its session answer (REQ-16 AC9). These go through getSession in the built app.

const GARAGE = 5

/** Stands in for the API: it names Garage for her cookie, nobody for any other, and fails the rest. */
class FakeApi {
  private server: Server

  constructor() {
    this.server = createServer((request, response) => {
      if (request.url === '/api/session') {
        if (request.headers.cookie?.includes('lotline_session=garage')) {
          response.writeHead(200, { 'content-type': 'application/json' })
          response.end(
            JSON.stringify({
              account_id: GARAGE,
              display_name: 'Garage',
              is_admin: false,
              email_confirmed: true,
              is_suspended: false,
              csrf_token: 'csrf-made-up',
            }),
          )
          return
        }
        response.writeHead(401, { 'content-type': 'application/json' })
        response.end('{"detail":"Sign in first."}')
        return
      }
      response.writeHead(500, { 'content-type': 'application/json' })
      response.end('{"detail":"failed on purpose"}')
    })
  }

  async start() {
    await new Promise<void>((resolve) => this.server.listen(0, '127.0.0.1', resolve))
    return `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`
  }

  stop() {
    this.server.closeAllConnections()
    this.server.close()
  }
}

/** The web server's error lines for lot 1308, opened with this cookie. */
async function openLot1308(cookie: string) {
  const api = new FakeApi()
  const frontEnd = new FrontEnd(port(9), { API_INTERNAL_URL: await api.start() })
  try {
    await frontEnd.ready()
    const answer = await fetch(`${frontEnd.url}/lots/1308?token=lt-3f9c1e`, {
      headers: { cookie: `lotline_session=${cookie}` },
    })
    expect(answer.status).toBe(500)
    await answer.text()
    // onRequestError writes its line once the page has failed; wait for that line itself.
    const lines = () =>
      frontEnd.output
        .split('\n')
        .filter((line) => line.startsWith('{'))
        .map((line) => ({ line, entry: JSON.parse(line) }))
        .filter(({ entry }) => entry.level === 'error' && entry.path === '/lots/1308')
    await expect.poll(() => lines().length).toBeGreaterThan(0)
    return lines()
  } finally {
    await frontEnd.stop()
    api.stop()
  }
}

test('Garage, signed in, opens lot 1308: the error line carries her user ID', async () => {
  const lines = await openLot1308('garage')
  for (const { line, entry } of lines) {
    expect(entry.request_id).toMatch(/^[0-9a-f-]{36}$/)
    expect(entry.user_id).toBe(GARAGE)
    expect(line).not.toContain('lt-3f9c1e')
    expect(line).not.toContain('lotline_session')
  }
})

test('a signed-out visitor opens lot 1308: the error line has no user ID', async () => {
  // The API answers 401 for a stale cookie, so getSession names nobody.
  const lines = await openLot1308('expired')
  for (const { entry } of lines) {
    expect(entry.request_id).toMatch(/^[0-9a-f-]{36}$/)
    expect('user_id' in entry).toBe(false)
  }
})
