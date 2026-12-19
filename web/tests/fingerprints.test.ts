import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { canonical, fingerprint, receiptCode } from '../lib/verify/fingerprints.ts'
import { seal } from '../lib/verify/seals.ts'
import type { LogEntry } from '../lib/verify/types.ts'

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
    const { seq, kind, data, previous } = entry
    assert.equal(canonical({ seq, kind, data, previous }), entry.canonical)
    assert.equal(await fingerprint(entry), entry.hash)
  })
}

for (const { name, data } of refused) {
  test(`no fingerprint for ${name}`, async () => {
    await assert.rejects(fingerprint({ seq: 1, kind: 'opened', data, previous: '0'.repeat(64) }), TypeError)
  })
}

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
