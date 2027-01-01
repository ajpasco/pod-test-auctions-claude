'use client'

import { useRouter } from 'next/navigation'
import { useEffect } from 'react'
import { LocalTime, useLocalTime } from '@/components/admin-log/local-time'
import { BidLog } from '@/components/bid-log/bid-log'
import { ButtonLink } from '@/components/button/button'
import { Message } from '@/components/message/message'
import { VerifyResult } from '@/components/verify-result/verify-result'
import type { LotOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './closed-result.module.css'

export const isClosed = ({ status }: Pick<LotOut, 'status'>) => status === 'sold' || status === 'unsold'

interface Props {
  /** The lot as it is now, with what the live connection has said since it loaded. */
  lot: LotOut
  /** The lot as the API last gave it, which alone names the winner. */
  loaded: LotOut
}

/**
 * Beside a closed lot's price: the winner and when it closed (REQ-4 AC6). A lot that closes while
 * open loads again without a reload, to learn its winner.
 */
export function ClosedTerms({ lot, loaded }: Props) {
  const router = useRouter()
  const known = isClosed(loaded)
  useEffect(() => {
    if (isClosed(lot) && !known) router.refresh()
  }, [lot, known, router])
  if (!known || !loaded.closed_at) return null
  if (loaded.status === 'unsold') {
    return (
      <div>
        <dt>Closed</dt>
        <dd>
          <Day time={loaded.closed_at} />
        </dd>
      </div>
    )
  }
  return (
    <div>
      <dt>Winner</dt>
      <dd className={styles.big}>Bidder {loaded.winner_bidder_number}</dd>
      <dd className={styles.quiet}>
        {loaded.viewer?.standing === 'won' ? (
          'That’s you'
        ) : (
          <>
            Closed <LocalTime time={loaded.closed_at} />
          </>
        )}
      </dd>
    </div>
  )
}

/** In place of the bid form on an unsold lot: why there is no winner, its log and its checks. */
export function UnsoldResult({ lot }: { lot: LotOut }) {
  return (
    <>
      <Message>No bids, so there is no winner.</Message>
      <BidLog auctionId={lot.auction_id} lotNumber={lot.lot_number} first={2} counts="entries" />
      <div className={styles.verify}>
        <VerifyResult lot={lot} />
      </div>
    </>
  )
}

/**
 * In place of the bid form on a sold lot, whose result sits with its price: its checks, and for the
 * winner the way to their order first: Pay while it awaits payment, and View order, the emails'
 * words, once it is Paid or Unpaid (REQ-8 AC1, AC4; BUG-171).
 */
export function SoldResult({ lot }: { lot: LotOut }) {
  const orderId = lot.viewer?.order_id
  if (orderId == null) return <VerifyResult lot={lot} primary />
  return (
    <div className={styles.actions}>
      {lot.viewer?.order_status === 'awaiting_payment' ? (
        <ButtonLink kind="primary" href={`/orders/${orderId}`}>
          Pay {formatPrice(lot.price_cents)}
        </ButtonLink>
      ) : (
        <ButtonLink href={`/orders/${orderId}`}>View order</ButtonLink>
      )}
      <VerifyResult lot={lot} />
    </div>
  )
}

/** The day, with the hour under it. */
function Day({ time }: { time: string }) {
  const [day, hour] = useLocalTime(time).split(', ')
  return (
    <time dateTime={time} className={styles.day}>
      <span className={styles.big}>{day}</span>
      <span className={styles.quiet}>{hour}</span>
    </time>
  )
}
