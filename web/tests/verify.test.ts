import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { CHECKS, type Verdict, verify } from '../lib/verify/checks.ts'
import type { SavedLog } from '../lib/verify/types.ts'

// pytest runs the same shared logs in api/tests/log/test_checks.py.
const folder = new URL('../../tests/vectors/auctions/', import.meta.url)

interface Case {
  name: string
  log: SavedLog
  expected: {
    failed: string[]
    bids: number
    winner: number | null
    price: number | null
    winning_maximum: number | null
    runner_up_maximum: number | null
    increment: number | null
    final_fingerprint: string
  }
}

function shared(name: string): Case {
  return JSON.parse(readFileSync(new URL(`${name}.json`, folder), 'utf8'))
}

const names = readdirSync(folder)
  .filter((file) => file.endsWith('.json'))
  .map((file) => file.slice(0, -'.json'.length))

function result(verdict: Verdict) {
  return {
    failed: verdict.failed,
    bids: verdict.bids,
    winner: verdict.winner,
    price: verdict.price,
    winning_maximum: verdict.winningMaximum,
    runner_up_maximum: verdict.runnerUpMaximum,
    increment: verdict.increment,
    final_fingerprint: verdict.finalFingerprint,
  }
}

test('the checks are the five the page shows, in its order', () => {
  assert.deepEqual([...CHECKS], ['chain', 'seals', 'rules', 'late', 'seller'])
})

test('every shared log is here', () => {
  for (const name of [
    'technics',
    'no-bids',
    'one-bidder',
    'extensions-ties-raise',
    'bad-changed',
    'bad-missing',
    'bad-swapped',
    'bad-late',
    'bad-salt',
    'bad-price',
    'bad-seller',
  ]) {
    assert.ok(names.includes(name), name)
  }
})

for (const name of names) {
  test(`shared log ${name}: the expected checks and result`, async () => {
    const { log, expected, name: about } = shared(name)
    assert.deepEqual(result(await verify(log)), expected, about)
  })
}

test('the Technics sale passes all five: Bidder 4, $780, $790, $770 and $10', async () => {
  const verdict = await verify(shared('technics').log)
  assert.deepEqual(verdict.failed, [])
  assert.equal(verdict.passed, true)
  assert.deepEqual(
    [verdict.winner, verdict.price, verdict.winningMaximum, verdict.runnerUpMaximum, verdict.increment],
    [4, 780_00, 790_00, 770_00, 10_00],
  )
})

test('a lot with no bids passes with no winner', async () => {
  const verdict = await verify(shared('no-bids').log)
  assert.deepEqual(verdict.failed, [])
  assert.deepEqual([verdict.winner, verdict.price, verdict.bids], [null, null, 0])
})

test('one bidder wins at the starting price with no runner-up', async () => {
  const verdict = await verify(shared('one-bidder').log)
  assert.deepEqual(verdict.failed, [])
  assert.equal(verdict.price, 250_00)
  assert.equal(verdict.runnerUpMaximum, null)
})

for (const [name, failed] of [
  ['bad-changed', ['chain']],
  ['bad-missing', ['chain']],
  ['bad-swapped', ['chain']],
  ['bad-late', ['late']],
  ['bad-salt', ['seals']],
  ['bad-price', ['rules']],
  ['bad-seller', ['seller']],
] as const) {
  test(`${name} fails the right check`, async () => {
    assert.deepEqual((await verify(shared(name).log)).failed, failed)
  })
}

test('a recorded result that differs from the closed entry fails the rules', async () => {
  const { log } = shared('technics')
  assert.deepEqual((await verify({ ...log, winner: 3 })).failed, ['rules'])
})

test('nonsense fails every check without throwing', async () => {
  const verdict = await verify({ entries: [{ seq: 'one' }] } as unknown as SavedLog)
  assert.deepEqual(verdict.failed, [...CHECKS])
})

test('the checks ask no server: they run on the log they are given', async () => {
  const fetching = globalThis.fetch
  globalThis.fetch = () => {
    throw new Error('The checks called a server')
  }
  try {
    assert.deepEqual((await verify(shared('technics').log)).failed, [])
  } finally {
    globalThis.fetch = fetching
  }
})
