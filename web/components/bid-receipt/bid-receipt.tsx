'use client'

import { useMemo } from 'react'
import { Button, ButtonAnchor } from '@/components/button/button'
import { CopyCode } from '@/components/copy-code/copy-code'
import { Dialog } from '@/components/dialog/dialog'
import { useOwnStanding } from '@/components/live-provider/live-provider'
import { Reconnecting } from '@/components/live-provider/reconnecting'
import { Message } from '@/components/message/message'
import { Tag } from '@/components/tag/tag'
import type { BidOut, LotOut } from '@/lib/api/generated/types.gen'
import { formatPrice, formatTime } from '@/lib/format'
import { withBid } from '@/lib/live'
import { bidCount, priceLabel, TimeLeft, useLiveLot } from './live-lot'
import styles from './bid-receipt.module.css'

const twoMinutes = 2 * 60 * 1000

interface Props {
  /** The lot, as the page has it. */
  lot: LotOut
  receipt: BidOut
  /** Back to the lot: to look at it, or to raise the bid. */
  onDone: () => void
}

/**
 * An accepted bid: its number and code, the bidder's maximum and the public price (REQ-3 AC12),
 * and the new end when it came in the last two minutes (REQ-4 AC1). The lot's price, bid count,
 * time left and the bidder's standing go on changing while it is open, as on the lot (REQ-5,
 * STR-61, BUG-214).
 */
export function BidReceipt({ lot: given, receipt, onDone }: Props) {
  // Until the page loads the lot again, the answer to the bid is the newer of the two.
  const atBid = useMemo(() => withBid(given, receipt), [given, receipt])
  const { lot, lastKnown } = useLiveLot(atBid)
  const own = useOwnStanding(lot.lot_number)
  const live = lot.status === 'live'
  // Only a later bid than this one can change where the bidder stands, and the live connection
  // says so with that bid. Until then the receipt's own answer is the newer.
  const later = lot.bid_count > receipt.bid_count ? (own ?? lot.viewer?.standing) : undefined
  const standing = live ? (later ?? (receipt.is_leading ? 'leading' : 'outbid')) : null
  const won = lot.status === 'sold' && lot.viewer?.standing === 'won'
  const maximum = formatPrice(receipt.maximum_cents)
  // An extension ends 2 minutes after its bid, so that is the server's time at the bid.
  const timeLeft = (className?: string) => (
    <TimeLeft
      lot={lot}
      lastKnown={lastKnown}
      className={className}
      now={receipt.extended ? Date.parse(receipt.ends_at) - twoMinutes : undefined}
    />
  )
  return (
    <Dialog
      title="Bid accepted"
      label={receipt.extended ? 'Bid accepted, auction extended' : undefined}
      above={standingTag(won ? 'won' : standing)}
      onClose={onDone}
    >
      <p className={styles.quiet}>
        {lot.title} · Bid {receipt.bid_number}
        {standing === 'outbid' ? '. Another bidder is still ahead.' : ''}
      </p>
      {lastKnown && <Reconnecting />}
      <dl className={styles.terms}>
        <div>
          <dt>{priceLabel(lot, lastKnown)}</dt>
          <dd className={styles.big}>{formatPrice(lot.price_cents)}</dd>
          <dd className={styles.quiet}>{bidCount(lot.bid_count)}</dd>
        </div>
        {receipt.extended ? (
          timeLeft(styles.big)
        ) : (
          <div>
            <dt>Your maximum</dt>
            <dd className={styles.big}>{maximum}</dd>
          </div>
        )}
      </dl>
      {receipt.extended && (
        <Message icon="clock">
          Your bid came in the last two minutes, so the auction {live ? 'now ends' : 'ended'} at{' '}
          {formatTime(lot.ends_at)}.
        </Message>
      )}
      <dl className={styles.pairs}>
        {receipt.extended ? (
          <div>
            <dt>Your maximum</dt>
            <dd>{maximum}</dd>
          </div>
        ) : (
          timeLeft()
        )}
      </dl>
      <CopyCode label="Receipt code" code={receipt.receipt_code} />
      <div className={styles.actions}>
        <Button kind="primary" onClick={onDone}>
          {standing === 'outbid' ? 'Raise bid' : 'View lot'}
        </Button>
        {/* Opens Verify a bid with this code, checked at once (REQ-3 AC12, REQ-10 AC6). Not a
            `Link`: the lot dialog's slot would stay open over Verify a bid (BUG-249). */}
        <ButtonAnchor href={`/verify?code=${encodeURIComponent(receipt.receipt_code)}`}>Check receipt</ButtonAnchor>
      </div>
    </Dialog>
  )
}

/** Where the bidder stands, as the lot says it: winning or outbid while live, won once sold. */
function standingTag(standing: 'leading' | 'outbid' | 'won' | 'lost' | null) {
  if (standing === 'leading' || standing === 'won') {
    return (
      <Tag kind="good" icon="check">
        {standing === 'won' ? 'You won' : "You're winning"}
      </Tag>
    )
  }
  if (standing === 'outbid') {
    return (
      <Tag kind="warning" icon="warn">
        You&apos;ve been outbid
      </Tag>
    )
  }
  return null
}
