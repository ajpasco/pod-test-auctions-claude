import { type Answer, call } from './client.ts'
import { placeBid as sendBid } from './generated/sdk.gen.ts'
import type { BidOut } from './generated/types.gen.ts'

/** The highest maximum the API takes (REQ-3 AC9). The form says so before anything is sent. */
export const HIGHEST_CENTS = 1_000_000_00

/**
 * Places a maximum bid from the browser. A retry with the same `clientToken` gets the first
 * receipt back, so a bid is placed once however often it is sent (REQ-3 AC13).
 */
export function placeBid(
  auctionId: number,
  maximumCents: number,
  clientToken: string,
  csrfToken: string,
): Promise<Answer<BidOut>> {
  return call((options) =>
    sendBid({
      ...options,
      path: { auction_id: auctionId },
      body: { maximum_cents: maximumCents, client_token: clientToken },
      headers: { 'X-CSRF-Token': csrfToken },
    }),
  )
}
