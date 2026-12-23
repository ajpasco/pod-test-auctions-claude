'use client'

import { useRouter } from 'next/navigation'
import { useEffect, useMemo } from 'react'
import { ButtonLink } from '@/components/button/button'
import { Countdown } from '@/components/countdown/countdown'
import { EmptyState } from '@/components/empty-state/empty-state'
import { useLive, useOwnStanding } from '@/components/live-provider/live-provider'
import { Tag } from '@/components/tag/tag'
import type { MyBidOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './my-bids.module.css'

type Standing = MyBidOut['standing']

/** Each standing in words, with an icon, because colour alone never shows it (REQ-14 AC7). */
const labels = {
  leading: (
    <Tag kind="good" icon="check">
      Leading
    </Tag>
  ),
  outbid: (
    <Tag kind="warning" icon="warn">
      Outbid
    </Tag>
  ),
  won: (
    <Tag kind="good" icon="check">
      Won
    </Tag>
  ),
  lost: <Tag icon="minus">Lost</Tag>,
  cancelled: (
    <Tag kind="bad" icon="x">
      Cancelled
    </Tag>
  ),
} satisfies Record<Standing, unknown>

/** The lot's status that each standing comes from, which its live messages carry. */
const statuses = {
  leading: 'live',
  outbid: 'live',
  won: 'sold',
  lost: 'sold',
  cancelled: 'cancelled',
} as const satisfies Record<Standing, string>

interface Props {
  bids: MyBidOut[]
  /** When the server read them. */
  now: number
}

/** Every lot the person bid on, or the way to the live auctions (REQ-7 AC5, AC6). */
export function MyBids({ bids, now }: Props) {
  return (
    <div className={styles.middle}>
      <h1 className={styles.title}>My bids</h1>
      {bids.length === 0 ? (
        <EmptyState icon="clock" text="You haven't bid yet.">
          <ButtonLink kind="primary" href="/">
            See live auctions
          </ButtonLink>
        </EmptyState>
      ) : (
        <ul>
          {bids.map((bid) => (
            <Row key={bid.auction_id} bid={bid} now={now} />
          ))}
        </ul>
      )}
    </div>
  )
}

/**
 * One lot, whose price, time left and standing change live (REQ-5 AC1). When it closes while the
 * page is open, the page is read again, because only the API knows who won.
 */
function Row({ bid, now }: { bid: MyBidOut; now: number }) {
  const router = useRouter()
  // The lot as its live messages give it. Every message is newer than the page's own reading.
  const read = useMemo(
    () => ({
      lot_number: bid.lot_number,
      status: statuses[bid.standing],
      price_cents: bid.price_cents,
      ends_at: bid.ends_at,
      bid_count: 0,
    }),
    [bid],
  )
  const lot = useLive(read)
  const own = useOwnStanding(bid.lot_number)
  const isOpen = lot.status === 'live'
  const hasClosed = read.status === 'live' && !isOpen
  useEffect(() => {
    if (hasClosed) router.refresh()
  }, [hasClosed, router])
  const standing: Standing = lot.status === 'cancelled' ? 'cancelled' : isOpen ? (own ?? bid.standing) : bid.standing
  const maximum = formatPrice(bid.maximum_cents)
  return (
    <li className={styles.row}>
      <img src={bid.photo.small_url} alt={`Photo of ${bid.title}`} />
      <div className={styles.what}>
        <h2>
          {/* Not a `Link`: it would open the lot over nothing, because this page's layout is
              not the catalog's. */}
          <a href={`/lots/${bid.lot_number}`}>{bid.title}</a>
        </h2>
        <p>
          {standing === 'cancelled' ? (
            `Your maximum ${maximum}`
          ) : (
            <>
              {formatPrice(lot.price_cents)} · your maximum {maximum}
              {isOpen && (
                <>
                  {' · '}
                  <span className={styles.left}>
                    <Countdown endsAt={lot.ends_at} now={now} /> left
                  </span>
                </>
              )}
            </>
          )}
        </p>
      </div>
      <div className={styles.end}>
        {labels[standing]}
        {standing === 'won' && bid.order_id !== null && (
          <ButtonLink kind="primary" href={`/orders/${bid.order_id}`}>
            Pay
          </ButtonLink>
        )}
      </div>
    </li>
  )
}
