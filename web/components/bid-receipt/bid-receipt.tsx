'use client'

import { Button } from '@/components/button/button'
import { CopyCode } from '@/components/copy-code/copy-code'
import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import { Tag } from '@/components/tag/tag'
import type { BidOut } from '@/lib/api/generated/types.gen'
import { formatPrice, formatTime } from '@/lib/format'
import styles from './bid-receipt.module.css'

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
  return (
    <Dialog
      title="Bid accepted"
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
        <div>
          <dt>Your maximum</dt>
          <dd className={styles.big}>{formatPrice(receipt.maximum_cents)}</dd>
        </div>
      </dl>
      {receipt.extended && (
        <Message icon="clock">
          Your bid came in the last two minutes, so the auction now ends at {formatTime(receipt.ends_at)}.
        </Message>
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
