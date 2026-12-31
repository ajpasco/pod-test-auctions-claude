import { type Answer, call } from './client.ts'
import { readLot, placeBid as sendBid } from './generated/sdk.gen.ts'
import type { BidOut, BidRefusedOut, LotOut } from './generated/types.gen.ts'

/** The highest maximum the API takes (REQ-3 AC9). The form says so before anything is sent. */
export const HIGHEST_CENTS = 1_000_000_00

/** A bid's answer. A refusal the API explains may name the address to report it to (REQ-18). */
export type BidAnswer = Answer<BidOut> & { supportEmail?: string }

/**
 * Places a maximum bid from the browser. A retry with the same `clientToken` gets the first
 * receipt back, so a bid is placed once however often it is sent (REQ-3 AC13).
 */
export async function placeBid(
  auctionId: number,
  maximumCents: number,
  clientToken: string,
  csrfToken: string,
): Promise<BidAnswer> {
  let supportEmail: string | undefined
  const answer = await call(async (options) => {
    const result = await sendBid({
      ...options,
      path: { auction_id: auctionId },
      body: { maximum_cents: maximumCents, client_token: clientToken },
      headers: { 'X-CSRF-Token': csrfToken },
    })
    const refusal = result.error as Partial<BidRefusedOut> | undefined
    if (typeof refusal?.support_email === 'string') supportEmail = refusal.support_email
    return result
  })
  // Only a refusal the API explained carries it, never a failed call.
  return !answer.ok && answer.code && supportEmail ? { ...answer, supportEmail } : answer
}

/**
 * The lot as it is now, read from the browser: when the live lot changes, and after a bid was
 * refused for a moved price. It holds the viewer's own minimum, maximum and standing.
 */
export function readLotNow(lotNumber: number): Promise<Answer<LotOut>> {
  return call((options) => readLot({ ...options, path: { lot_number: lotNumber } }))
}
