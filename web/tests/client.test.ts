import assert from 'node:assert/strict'
import { createServer, type RequestListener } from 'node:http'
import type { AddressInfo } from 'node:net'
import { test } from 'node:test'
import { call } from '../lib/api/client.ts'
import { createClient } from '../lib/api/generated/client/index.ts'
import { readMe } from '../lib/api/generated/sdk.gen.ts'

const failed = { ok: false, message: "That didn't go through. Try again.", fields: {} }

/** Reads the account from an API that answers as given. */
async function ask(answer: RequestListener) {
  const server = createServer(answer).listen(0, '127.0.0.1')
  await new Promise((resolve) => server.once('listening', resolve))
  const baseUrl = `http://127.0.0.1:${(server.address() as AddressInfo).port}`
  try {
    return await call((options) => readMe({ ...options, client: createClient({ baseUrl }) }))
  } finally {
    server.closeAllConnections()
    server.close()
  }
}

const json =
  (status: number, body: unknown): RequestListener =>
  (_, response) => {
    response.writeHead(status, { 'content-type': 'application/json' })
    response.end(JSON.stringify(body))
  }

test('an accepted call gives its data', async () => {
  const data = { display_name: 'Priya Raman' }
  assert.deepEqual(await ask(json(200, data)), { ok: true, data })
})

test("a refused call gives the API's own message, and the one for each field", async () => {
  const refusal = { code: 'invalid', message: 'Check the form.', fields: { title: 'Enter a title.' } }
  assert.deepEqual(await ask(json(422, refusal)), { ok: false, ...refusal })
  assert.deepEqual(await ask(json(401, { code: 'not_signed_in', message: 'Sign in to continue.' })), {
    ok: false,
    code: 'not_signed_in',
    message: 'Sign in to continue.',
    fields: {},
  })
})

test('a call that fails gives the shared message', async () => {
  assert.deepEqual(await ask(json(500, { code: 'broken', message: 'Not for people.' })), failed)
  assert.deepEqual(await ask(json(404, 'no such page')), failed)
  assert.deepEqual(await ask((request) => request.socket.destroy()), failed)
})

test('a call with no whole answer in 10 seconds gives the shared message', async () => {
  const started = performance.now()
  const answers = await Promise.all([
    ask(() => {}),
    ask((_, response) => {
      response.writeHead(200, { 'content-type': 'application/json' })
      response.write('{"display_name":')
    }),
  ])
  const seconds = (performance.now() - started) / 1000
  assert.deepEqual(answers, [failed, failed])
  assert.ok(seconds > 9.5 && seconds < 11.5, `it took ${seconds} seconds`)
})
