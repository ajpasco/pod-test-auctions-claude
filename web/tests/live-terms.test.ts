import assert from 'node:assert/strict'
import { test } from 'node:test'
import { type LotState, readMessage, withLive } from '../lib/live.ts'

// STR-82: each live message carries the increment at the lot's price and the lot's start
// (BUG-190, BUG-128; REQ-5 AC1, REQ-3 AC2, REQ-2 AC2).

const older: LotState = {
  lot_number: 1312,
  status: 'scheduled',
  price_cents: 90_000,
  bid_count: 0,
  ends_at: '2027-01-04T00:05:00Z',
}

const newer: LotState = {
  ...older,
  price_cents: 95_000,
  ends_at: '2027-01-09T00:05:00Z',
  increment_cents: 1_000,
  starts_at: '2027-01-02T00:05:00Z',
}

/** The lot as the page loaded it, with its own increment and start. */
const loaded = {
  lot_number: 1312,
  title: '1982 Masi Gran Criterium',
  status: 'scheduled' as const,
  price_cents: 90_000,
  bid_count: 0,
  ends_at: '2027-01-03T00:05:00Z',
  starts_at: '2026-12-31T00:05:00Z',
  increment_cents: 500,
}

test('a message keeps its increment and start', () => {
  assert.deepEqual(readMessage(JSON.stringify(newer)), newer)
})

test('a message without them, as an older API copy sends, is still read', () => {
  const read = readMessage(JSON.stringify(older))
  assert.deepEqual(read, older)
  assert.equal(read && 'increment_cents' in read, false)
  assert.equal(read && 'starts_at' in read, false)
})

test('an increment or start of the wrong kind is left out, and the rest is read', () => {
  const wrong = { ...newer, increment_cents: '1000', starts_at: 5 }
  assert.deepEqual(readMessage(JSON.stringify(wrong)), {
    ...older,
    price_cents: 95_000,
    ends_at: '2027-01-09T00:05:00Z',
  })
})

test('the live state replaces the lot’s increment and start', () => {
  assert.deepEqual(withLive(loaded, newer), {
    ...loaded,
    price_cents: 95_000,
    ends_at: '2027-01-09T00:05:00Z',
    increment_cents: 1_000,
    starts_at: '2027-01-02T00:05:00Z',
  })
})

test('a bid into the next band changes "Bids rise by" from $10 to $25', () => {
  const open = { ...loaded, status: 'live' as const, price_cents: 99_500, bid_count: 1, increment_cents: 1_000 }
  const bid: LotState = {
    lot_number: 1312,
    status: 'live',
    price_cents: 100_000,
    bid_count: 2,
    ends_at: loaded.ends_at,
    increment_cents: 2_500,
    starts_at: loaded.starts_at,
  }
  assert.equal(withLive(open, bid).increment_cents, 2_500)
})

test('a state without them keeps the lot’s own increment and start', () => {
  const taken = withLive(loaded, older)
  assert.equal(taken.increment_cents, 500)
  assert.equal(taken.starts_at, '2026-12-31T00:05:00Z')
  assert.equal(taken.price_cents, 90_000)
  assert.equal(taken.ends_at, '2027-01-04T00:05:00Z')
})

test('a lot that has no increment or start of its own is still taken', () => {
  const card = {
    lot_number: 1312,
    status: 'scheduled' as const,
    price_cents: 90_000,
    bid_count: 0,
    ends_at: '2027-01-03T00:05:00Z',
  }
  const taken = withLive(card, older)
  assert.deepEqual(taken, { ...card, ends_at: '2027-01-04T00:05:00Z' })
})
