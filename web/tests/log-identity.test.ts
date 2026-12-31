import assert from 'node:assert/strict'
import { test } from 'node:test'

// STR-87: the front end's server logs the signed-in user's ID and replaces email-shaped text
// with "[email]" (REQ-16 AC9, D-20g).

// `log` keeps the console.log it finds when first loaded, so this capture is installed first.
const written: string[] = []
const original = console.log
console.log = (line: string) => written.push(line)
const { logLine, rememberUser } = await import('../lib/log.ts')
const { onRequestError } = await import('../instrumentation.ts')
console.log = original

const GARAGE = 5

type ErrorRequest = Parameters<typeof onRequestError>[1]
type ErrorContext = Parameters<typeof onRequestError>[2]
const context: ErrorContext = {
  routerKind: 'App Router',
  routePath: '/lots/[lot]',
  routeType: 'render',
  renderSource: 'react-server-components',
  revalidateReason: undefined,
}

/** The line onRequestError writes for an error in a page asked for with these headers. */
async function errorLine(path: string, headers: ErrorRequest['headers']) {
  const before = written.length
  await onRequestError(
    new Error('The lot failed to render'),
    { path, method: 'GET', headers },
    context,
  )
  const lines = written.slice(before)
  assert.equal(lines.length, 1)
  return { line: lines[0], entry: JSON.parse(lines[0]) }
}

test('Garage, signed in, opens lot 1308: the line carries their user ID', () => {
  // What getSession does once the API names who is signed in for this request.
  rememberUser('3a27166f-1308-4421-bafc-000000000001', GARAGE)
  const entry = JSON.parse(
    logLine('info', ['Opened the lot'], {
      request_id: '3a27166f-1308-4421-bafc-000000000001',
    }),
  )
  assert.equal(entry.user_id, GARAGE)
})

test('a signed-out visitor opens lot 1308: no user ID, and no error', async () => {
  const { entry } = await errorLine('/lots/1308', {
    'x-request-id': '3a27166f-1308-4421-bafc-000000000002',
  })
  assert.equal(entry.request_id, '3a27166f-1308-4421-bafc-000000000002')
  assert.equal('user_id' in entry, false)
})

test('an error in a page for a signed-in user carries the request and user IDs only', async () => {
  const requestId = '3a27166f-1308-4421-bafc-000000000003'
  rememberUser(requestId, GARAGE)
  const { line, entry } = await errorLine('/lots/1308?token=lt-3f9c1e', {
    'x-request-id': requestId,
    cookie: 'lotline_session=ck-7d21f0',
  })
  assert.equal(entry.request_id, requestId)
  assert.equal(entry.user_id, GARAGE)
  assert.equal(entry.path, '/lots/1308')
  assert.ok(!line.includes('lt-3f9c1e'))
  assert.ok(!line.includes('ck-7d21f0'))
})

test('another request by nobody signed in does not take a user ID', () => {
  rememberUser('3a27166f-1308-4421-bafc-000000000004', GARAGE)
  const entry = JSON.parse(
    logLine('info', ['Opened the lot'], {
      request_id: '3a27166f-1308-4421-bafc-000000000005',
    }),
  )
  assert.equal('user_id' in entry, false)
})

test('an email address in a message becomes [email]', () => {
  const entry = JSON.parse(logLine('error', ['Delivery to qa16@example.com failed']))
  assert.equal(entry.message, 'Delivery to [email] failed')
})

test('an address with a query and an email in its path', () => {
  const line = logLine('error', ['Failed to render /profiles/qa16@example.com?token=lt-3f9c1e now'])
  assert.ok(!line.includes('qa16@example.com'))
  assert.ok(!line.includes('lt-3f9c1e'))
  assert.equal(JSON.parse(line).message, 'Failed to render /profiles/[email] now')
})

test('an email address in an error page path becomes [email]', async () => {
  const { line, entry } = await errorLine('/qa16@example.com', {
    'x-request-id': '3a27166f-1308-4421-bafc-000000000006',
  })
  assert.ok(!line.includes('qa16@example.com'))
  assert.equal(entry.path, '/[email]')
})
