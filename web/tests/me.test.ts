import assert from 'node:assert/strict'
import { createServer, type IncomingHttpHeaders } from 'node:http'
import type { AddressInfo } from 'node:net'
import { test } from 'node:test'
import { getMe } from '../lib/api/me.ts'

/** Runs `ask` with an API that always answers the same way, and returns what it was sent. */
async function withApi(status: number, body: unknown, ask: (url: string) => Promise<void>) {
  let sent: { url?: string; headers: IncomingHttpHeaders } | undefined
  const server = createServer((request, response) => {
    sent = { url: request.url, headers: request.headers }
    response.writeHead(status, { 'content-type': 'application/json' })
    response.end(JSON.stringify(body))
  }).listen(0, '127.0.0.1')
  await new Promise((resolve) => server.once('listening', resolve))
  try {
    await ask(`http://127.0.0.1:${(server.address() as AddressInfo).port}`)
  } finally {
    server.close()
  }
  return sent
}

test('the account is read with the session of the person asking', async () => {
  const sent = await withApi(200, { display_name: 'Priya Raman' }, async (url) => {
    assert.deepEqual(await getMe(url, 'lotline_session=abc'), { display_name: 'Priya Raman' })
  })
  assert.equal(sent?.url, '/api/me')
  assert.equal(sent?.headers.cookie, 'lotline_session=abc')
})

test('no session reads as signed out', async () => {
  await withApi(401, { code: 'not_signed_in', message: 'Sign in to continue.' }, async (url) => {
    assert.equal(await getMe(url, ''), null)
  })
})

test('any other failure is an error, not signed out', async () => {
  await withApi(500, {}, async (url) => {
    await assert.rejects(getMe(url, 'lotline_session=abc'))
  })
  await assert.rejects(getMe('http://127.0.0.1:1', 'lotline_session=abc'))
})
