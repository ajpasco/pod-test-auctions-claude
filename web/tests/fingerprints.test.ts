import assert from 'node:assert/strict'
import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { body, canonical, FIRST_PREVIOUS, fingerprint, receiptCode } from '../lib/verify/fingerprints.ts'
import { seal } from '../lib/verify/seals.ts'
import type { Json, LogEntry } from '../lib/verify/types.ts'

// pytest runs the same cases in api/tests/log/test_chain.py.
function vectors(name: string) {
  return JSON.parse(readFileSync(new URL(`../../tests/vectors/${name}.json`, import.meta.url), 'utf8'))
}

const { entries, receipt_codes, refused } = vectors('fingerprints') as {
  entries: (LogEntry & { name: string; canonical: string })[]
  receipt_codes: { bid: number; hash: string; code: string }[]
  refused: { name: string; data: LogEntry['data'] }[]
}
const { seals } = vectors('seals') as {
  seals: { maximum_cents: number; salt: string; seal: string }[]
}

for (const entry of entries) {
  test(`fingerprint: ${entry.name}`, async () => {
    assert.equal(canonical(body(entry)), entry.canonical)
    assert.equal(await fingerprint(entry.previous, body(entry)), entry.hash)
  })
}

test('a fingerprint is the SHA-256 of the previous one followed by the body (REQ-19 AC1)', () => {
  // Worked out here with Node's own crypto, not the checker's function.
  assert.ok(entries.length > 0)
  for (const entry of entries) {
    const joined = createHash('sha256').update(entry.previous + entry.canonical, 'utf8').digest('hex')
    assert.equal(joined, entry.hash, entry.name)
  }
  assert.deepEqual([entries[0]!.seq, entries[0]!.previous], [1, '0'.repeat(64)])
  assert.equal(FIRST_PREVIOUS, '0'.repeat(64))
})

test('a new first entry follows 64 zeros and names its lot', async () => {
  const first = { lot: 1268, seq: 1, kind: 'opened' as const, data: { start: 2425, reason: 'Déjà vu' } }
  const text = '{"data":{"reason":"Déjà vu","start":2425},"kind":"opened","lot":1268,"seq":1}'
  assert.equal(canonical(body(first)), text)
  const expected = createHash('sha256').update('0'.repeat(64) + text, 'utf8').digest('hex')
  assert.equal(await fingerprint(FIRST_PREVIOUS, body(first)), expected)
})

for (const previous of ['', '0'.repeat(63), 'A'.repeat(64), 'g'.repeat(64)]) {
  test(`no fingerprint after ${JSON.stringify(previous)}`, async () => {
    await assert.rejects(fingerprint(previous, { lot: 1 }), TypeError)
  })
}

for (const { name, data } of refused) {
  test(`no fingerprint for ${name}`, async () => {
    await assert.rejects(fingerprint('0'.repeat(64), body({ lot: 1, seq: 1, kind: 'opened', data })), TypeError)
  })
}

// The founder's sample (REQ-19 AC3). This reader lives only in the tests: it rebuilds each record's
// body, {bidder, lot, seal, seq, time}, and chains them through the checker's own function.
const sample = vectors('sample-1268') as {
  lot: number
  bids: { bidder: number; seq: number; time: number; seal: string; hash: string; code: string }[]
}

async function rebuilt(records: typeof sample.bids) {
  let previous = FIRST_PREVIOUS
  const found: [string, string][] = []
  for (const { bidder, seq, time, seal } of records) {
    const record: Json = { bidder, lot: sample.lot, seal, seq, time }
    previous = await fingerprint(previous, record)
    found.push([previous, receiptCode(seq, previous)])
  }
  return found
}

test('the founder’s sample gives all 19 fingerprints and codes', async () => {
  assert.equal(sample.bids.length, 19)
  assert.deepEqual(
    await rebuilt(sample.bids),
    sample.bids.map(({ hash, code }) => [hash, code]),
  )
})

test('a receipt code is the bid number and 12 characters of the fingerprint', () => {
  assert.ok(receipt_codes.length > 0)
  for (const { bid, hash, code } of receipt_codes) assert.equal(receiptCode(bid, hash), code)
})

test('a seal covers the maximum and its salt', async () => {
  assert.ok(seals.length > 0)
  for (const { maximum_cents, salt, seal: expected } of seals) {
    assert.equal(await seal(maximum_cents, salt), expected)
  }
})
