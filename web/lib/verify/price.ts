// The same rule as api/app/auctions/price.py. The cases in tests/vectors/ keep the two equal.

import { increment } from './increments.ts'

/** One accepted bid. `bidder` is the bidder's number in the auction. */
export type Maximum = { bidder: number; maximumCents: number }

export type Standing = { leader: number; priceCents: number }

/** There is no leader or price before the first bid. */
export class NoMaximums extends Error {
  name = 'NoMaximums'
}

/** A maximum is below the starting price, so it should never have been accepted. */
export class BelowStartingPrice extends Error {
  name = 'BelowStartingPrice'
}

/** The leader and the price after these bids, given in the order they were accepted. */
export function standing(maximums: readonly Maximum[], startingPriceCents: number): Standing {
  // The sort keeps equal maximums in order, so the earlier bid leads.
  const ranked = maximums.toSorted((a, b) => b.maximumCents - a.maximumCents)
  const leading = ranked[0]
  if (!leading) throw new NoMaximums()
  if (ranked.some((each) => each.maximumCents < startingPriceCents)) throw new BelowStartingPrice()
  const second = ranked.find((each) => each.bidder !== leading.bidder)
  if (!second) return { leader: leading.bidder, priceCents: startingPriceCents }
  const fullStep = second.maximumCents + increment(second.maximumCents)
  return { leader: leading.bidder, priceCents: Math.min(fullStep, leading.maximumCents) }
}

/** The lowest maximum this bidder may enter next. `bidder` is null for someone with no bids. */
export function lowestNext(maximums: readonly Maximum[], startingPriceCents: number, bidder: number | null): number {
  if (maximums.length === 0) return startingPriceCents
  const price = standing(maximums, startingPriceCents).priceCents
  const own = maximums.filter((each) => each.bidder === bidder).map((each) => each.maximumCents)
  // A bidder must also go above their own highest maximum, which matters only to the leader.
  return Math.max(price + increment(price), Math.max(0, ...own) + 1)
}
