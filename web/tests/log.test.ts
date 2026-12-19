import assert from 'node:assert/strict'
import { test } from 'node:test'
import { logLine } from '../lib/log.ts'

test('a log line is one JSON object', () => {
  const line = logLine('error', ['It failed\nbadly', { code: 7 }], { request_id: 'r1' })
  assert.ok(!line.includes('\n'))
  const entry = JSON.parse(line)
  assert.equal(entry.level, 'error')
  assert.equal(entry.request_id, 'r1')
  assert.match(entry.message, /It failed\nbadly.*7/s)
  assert.ok(!Number.isNaN(Date.parse(entry.time)))
})

test('query values are removed from addresses', () => {
  const error = new Error('Failed to open http://api:8000/api/x?token=lt-3f9c1e&next=/a')
  const line = logLine('error', ['Failed to proxy /reset-password?token=lt-3f9c1e now', error])
  assert.ok(!line.includes('lt-3f9c1e'))
  assert.match(line, /\/reset-password/)
  assert.match(line, / now/)
})

test('questions in ordinary text are kept', () => {
  assert.match(logLine('info', ['Ready? Yes.']), /Ready\? Yes\./)
})
