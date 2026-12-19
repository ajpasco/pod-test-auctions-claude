import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { increment } from '../lib/verify/increments.ts'
import { lowestNext, type Maximum, standing } from '../lib/verify/price.ts'

// pytest runs the same cases in api/tests/auctions/test_price.py.
function vectors(name: string) {
  return JSON.parse(readFileSync(new URL(`../../tests/vectors/${name}.json`, import.meta.url), 'utf8'))
}

type Case = {
  name: string
  starting_price_cents: number
  maximums: { bidder: number; maximum_cents: number }[]
}

const { standings, lowest_next, refused } = vectors('price') as {
  standings: (Case & { leader: number; price_cents: number })[]
  lowest_next: (Case & { bidder: number | null; lowest_cents: number })[]
  refused: (Case & { error: string })[]
}
const { increments } = vectors('increments') as {
  increments: { amount_cents: number; increment_cents: number }[]
}

function maximums(cases: Case): Maximum[] {
  return cases.maximums.map(({ bidder, maximum_cents }) => ({ bidder, maximumCents: maximum_cents }))
}

test('the increment on each side of every step', () => {
  assert.ok(increments.length > 0)
  for (const { amount_cents, increment_cents } of increments) {
    assert.equal(increment(amount_cents), increment_cents, `the increment for ${amount_cents} cents`)
  }
})

for (const each of standings) {
  test(`the leader and the price: ${each.name}`, () => {
    assert.deepEqual(standing(maximums(each), each.starting_price_cents), {
      leader: each.leader,
      priceCents: each.price_cents,
    })
  })
}

for (const each of lowest_next) {
  test(`the lowest next maximum: ${each.name}`, () => {
    assert.equal(lowestNext(maximums(each), each.starting_price_cents, each.bidder), each.lowest_cents)
  })
}

for (const each of refused) {
  test(`no price: ${each.name}`, () => {
    assert.throws(() => standing(maximums(each), each.starting_price_cents), { name: each.error })
  })
}

test('no next maximum after one below the starting price', () => {
  assert.throws(() => lowestNext([{ bidder: 1, maximumCents: 4999 }], 5000, 2), { name: 'BelowStartingPrice' })
})
