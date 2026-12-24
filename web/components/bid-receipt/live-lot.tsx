'use client'

import { LocalTime } from '@/components/admin-log/local-time'
import { Countdown } from '@/components/countdown/countdown'
import { useLive, useReconnecting } from '@/components/live-provider/live-provider'
import { StatusTag } from '@/components/tag/status-tag'
import type { LotOut } from '@/lib/api/generated/types.gen'

/**
 * The lot with its latest price, bid count, status and end, for the receipt and the refusal
 * screens as for the lot itself. `lastKnown` says a live lot's are only the last known ones,
 * because the connection is down (REQ-5 AC2, rule 23).
 */
export function useLiveLot(given: LotOut) {
  const lot = useLive(given)
  const lastKnown = useReconnecting() && lot.status === 'live'
  return { lot, lastKnown }
}

/** What the lot's price is, as the lot names it. */
export function priceLabel({ status, bid_count: bids }: LotOut, lastKnown: boolean) {
  if (lastKnown) return bids === 0 ? 'Last known price' : 'Last known bid'
  if (bids === 0) return 'Starting price'
  if (status === 'sold') return 'Winning price'
  return status === 'live' ? 'Current bid' : 'Last price'
}

export const bidCount = (bids: number) => `${bids} ${bids === 1 ? 'bid' : 'bids'}`

interface TimeLeftProps {
  lot: LotOut
  lastKnown: boolean
  /** The class of the value, so it can be drawn large. */
  className?: string
  /** The server's time to draw first, when the page knows better than the lot. */
  now?: number
}

/**
 * One row of a description list: the time left while the lot is live, its last known end while
 * the connection is down, and how it ended once it has.
 */
export function TimeLeft({ lot, lastKnown, className, now = Date.parse(lot.now) }: TimeLeftProps) {
  if (lastKnown) {
    return (
      <div>
        <dt>Last known end</dt>
        <dd className={className}>
          <LocalTime time={lot.ends_at} />
        </dd>
      </div>
    )
  }
  if (lot.status !== 'live') {
    return (
      <div>
        <dt>Auction</dt>
        <dd className={className}>
          <StatusTag status={lot.status} />
        </dd>
      </div>
    )
  }
  return (
    <div>
      <dt>Ends in</dt>
      <dd className={className}>
        <Countdown endsAt={lot.ends_at} now={now} />
      </dd>
    </div>
  )
}
