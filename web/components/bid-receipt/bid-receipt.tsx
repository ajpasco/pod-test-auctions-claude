'use client'

import { Button } from '@/components/button/button'
import { CopyCode } from '@/components/copy-code/copy-code'
import { Countdown } from '@/components/countdown/countdown'
import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import { Tag } from '@/components/tag/tag'
import type { BidOut } from '@/lib/api/generated/types.gen'
import { formatPrice, formatTime } from '@/lib/format'
import styles from './bid-receipt.module.css'

const twoMinutes = 2 * 60 * 1000

interface Props {
  /** The lot's title. */
  title: string
  receipt: BidOut
  /** Back to the lot: to look at it, or to raise the bid. */
  onDone: () => void
}

/** An accepted bid: its number and code, the bidder's maximum and the public price (REQ-3 AC12),
 * and the new end when it came in the last two minutes (REQ-4 AC1). */
export function BidReceipt({ title, receipt, onDone }: Props) {
  const leading = receipt.is_leading
  const maximum = formatPrice(receipt.maximum_cents)
  return (
    <Dialog
      title="Bid accepted"
      label={receipt.extended ? 'Bid accepted, auction extended' : undefined}
      above={
        <Tag kind={leading ? 'good' : 'warning'} icon={leading ? 'check' : 'warn'}>
          {leading ? "You're winning" : "You've been outbid"}
        </Tag>
      }
      onClose={onDone}
    >
      <p className={styles.quiet}>
        {title} · Bid {receipt.bid_number}
        {leading ? '' : ". Another bidder's maximum is higher."}
      </p>
      <dl className={styles.terms}>
        <div>
          <dt>Current bid</dt>
          <dd className={styles.big}>{formatPrice(receipt.price_cents)}</dd>
        </div>
        {receipt.extended ? (
          <div>
            <dt>Ends in</dt>
            <dd className={styles.big}>
              {/* An extension ends 2 minutes after its bid, so that is the server's time at the bid. */}
              <Countdown endsAt={receipt.ends_at} now={Date.parse(receipt.ends_at) - twoMinutes} />
            </dd>
          </div>
        ) : (
          <div>
            <dt>Your maximum</dt>
            <dd className={styles.big}>{maximum}</dd>
          </div>
        )}
      </dl>
      {receipt.extended && (
        <>
          <Message icon="clock">
            Your bid came in the last two minutes, so the auction now ends at {formatTime(receipt.ends_at)}.
          </Message>
          <dl className={styles.pairs}>
            <div>
              <dt>Your maximum</dt>
              <dd>{maximum}</dd>
            </div>
          </dl>
        </>
      )}
      <CopyCode label="Receipt code" code={receipt.receipt_code} />
      <div className={styles.actions}>
        <Button kind="primary" onClick={onDone}>
          {leading ? 'View lot' : 'Raise bid'}
        </Button>
      </div>
    </Dialog>
  )
}
