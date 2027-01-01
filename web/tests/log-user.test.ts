import assert from 'node:assert/strict'
import { test } from 'node:test'

// STR-87 (BUG-195): getSession hands the log a promise of the user's ID. Once it has answered,
// every later line for that request carries the ID, not only onRequestError's (REQ-16 AC9).

const { logLine, rememberUser } = await import('../lib/log.ts')

const GARAGE = 5

test("a line written after the session call answers carries the user's ID", async () => {
  const requestId = '3a27166f-1308-4421-bafc-000000000011'
  const userId = Promise.resolve(GARAGE)
  rememberUser(requestId, userId)
  await userId
  // rememberUser's own handler runs after this await's, so wait one more turn for it.
  await new Promise((resolve) => setImmediate(resolve))
  const entry = JSON.parse(logLine('info', ['Opened the lot'], { request_id: requestId }))
  assert.equal(entry.user_id, GARAGE)
})

test('a session call that names nobody leaves the line without a user ID', async () => {
  const requestId = '3a27166f-1308-4421-bafc-000000000012'
  const userId = Promise.resolve(undefined)
  rememberUser(requestId, userId)
  await userId
  await new Promise((resolve) => setImmediate(resolve))
  const entry = JSON.parse(logLine('info', ['Opened the lot'], { request_id: requestId }))
  assert.equal('user_id' in entry, false)
})
