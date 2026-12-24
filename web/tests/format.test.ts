import assert from 'node:assert/strict'
import { test } from 'node:test'
import { formatPrice, formatTime, formatTimeLeft } from '../lib/format.ts'

test('a price shows its cents only when it has some', () => {
  assert.equal(formatPrice(123450), '$1,234.50')
  assert.equal(formatPrice(12950000), '$129,500')
  assert.equal(formatPrice(50), '$0.50')
  assert.equal(formatPrice(1005), '$10.05')
  assert.equal(formatPrice(0), '$0')
})

test('one time reads in the zone of the person looking', () => {
  const time = '2026-12-21T00:05:00Z'
  assert.equal(formatTime(time, 'America/New_York'), 'Dec 20, 7:05 PM EST')
  assert.equal(formatTime(time, 'America/Los_Angeles'), 'Dec 20, 4:05 PM PST')
})

test('with no zone named, a time reads in the zone of this device', (t) => {
  const { TZ } = process.env
  t.after(() => {
    if (TZ === undefined) delete process.env.TZ
    else process.env.TZ = TZ
  })
  process.env.TZ = 'America/Chicago'
  assert.equal(formatTime('2026-07-01T12:30:00Z'), 'Jul 1, 7:30 AM CDT')
})

test('time left changes unit at exactly 1 day, 1 hour, 1 minute and 0', () => {
  const minute = 60
  const hour = 60 * minute
  const day = 24 * hour
  const cases: [number, string][] = [
    [2 * day + 4 * hour, '2d 4h'],
    [day, '1d 0h'],
    [day - 1, '23h 59m 59s'],
    [3 * hour + 20 * minute, '03h 20m 00s'],
    [hour, '01h 00m 00s'],
    [hour - 1, '59m 59s'],
    [48 * minute + 5, '48m 05s'],
    [minute, '1m 00s'],
    [minute - 1, '59s'],
    [0, '0s'],
    [-5, '0s'],
  ]
  for (const [seconds, text] of cases) assert.equal(formatTimeLeft(seconds), text)
})

test('time left has seconds under a day, with two digits for each part (REQ-26)', () => {
  const minute = 60
  const hour = 60 * minute
  const day = 24 * hour
  const cases: [number, string][] = [
    [2 * day + 4 * hour + 10 * minute, '2d 4h'],
    [day, '1d 0h'],
    [2 * hour + 25 * minute + 37, '02h 25m 37s'],
    [hour, '01h 00m 00s'],
    [10 * hour, '10h 00m 00s'],
    [10 * hour - 1, '09h 59m 59s'],
    [12 * minute + 30, '12m 30s'],
    [45, '45s'],
  ]
  for (const [seconds, text] of cases) assert.equal(formatTimeLeft(seconds), text)
})
