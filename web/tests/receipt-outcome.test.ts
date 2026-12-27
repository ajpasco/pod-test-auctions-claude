import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { checkReceipt } from '../lib/verify/checks.ts'
import type { SavedLog } from '../lib/verify/types.ts'

// BUG-250: a receipt's won or lost sentence comes only from a file that is unbroken from end to
// end, and its seal is the one shown beside its own entry.

const folder = new URL('../../tests/vectors/auctions/', import.meta.url)
const technics = (): SavedLog =>
  JSON.parse(readFileSync(new URL('technics.json', folder), 'utf8')).log

const codeOf = (log: SavedLog, bid: number) =>
  log.entries.find(({ kind, data }) => kind === 'bid' && data.bid === bid)!.code!

test('a closed entry changed after the receipt’s entry gives no won or lost sentence', async () => {
  const log = technics()
  const code = codeOf(log, 6)
  const closing = log.entries.find(({ kind }) => kind === 'closed')!
  closing.data.winner = 2
  closing.data.price = 999_00
  log.winner = 2
  log.price = 999_00
  const found = await checkReceipt(log, code)
  // The receipt's own entry still checks out.
  assert.deepEqual([found.fingerprint, found.seal], [true, true])
  assert.equal(found.outcome, null)
})

test('a file whose winner and price differ from its closed entry gives no sentence', async () => {
  const log = technics()
  log.price = 700_00
  const found = await checkReceipt(log, codeOf(log, 9))
  assert.equal(found.outcome, null)
})

test('a removed bid after the receipt’s does not fail the seal of a bid that matches it', async () => {
  const log = technics()
  const code = codeOf(log, 4)
  // Bid 5, after bid 4: the chain breaks after bid 4's entry, and the reveal still holds bid 5.
  const at = log.entries.findIndex(({ kind, data }) => kind === 'bid' && data.bid === 5)
  log.entries.splice(at, 1)
  const found = await checkReceipt(log, code)
  assert.deepEqual([found.fingerprint, found.seal], [true, true])
  assert.equal(found.outcome, null)
})

test('a clean file still says whether the bid won', async () => {
  const log = technics()
  assert.deepEqual((await checkReceipt(log, codeOf(log, 8))).outcome, { won: false, winner: 4, price: 780_00 })
})
