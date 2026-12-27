import { type Answer, call } from './client.ts'
import { readBidLog, readSavedLog } from './generated/sdk.gen.ts'
import type { BidLogOut, SavedLogOut } from './generated/types.gen.ts'

/** The newest entries of an auction's log, or the newest before entry `before`. From the browser. */
export function getLogPage(auctionId: number, before?: number): Promise<Answer<BidLogOut>> {
  return call((options) =>
    readBidLog({ ...options, path: { auction_id: auctionId }, query: { before } }),
  )
}

/** The whole log, oldest entry first, as **Save log** downloads it. From the browser. */
export function getSavedLog(auctionId: number): Promise<Answer<SavedLogOut>> {
  return call((options) => readSavedLog({ ...options, path: { auction_id: auctionId } }))
}

/**
 * A lot's bid history: its newest bids, or the newest before entry `before`. On a closed lot the
 * first page also holds the reveal entry, which gives the maximums. From the browser.
 */
export function getBidHistory(auctionId: number, before?: number): Promise<Answer<BidLogOut>> {
  return call((options) =>
    readBidLog({ ...options, path: { auction_id: auctionId }, query: { before, only: 'bids' } }),
  )
}
