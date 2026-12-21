'use client'

import { Button } from '@/components/button/button'
import { Countdown } from '@/components/countdown/countdown'
import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import type { LotOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './bid-review.module.css'

interface Props {
  lot: LotOut
  maximumCents: number
  /** While the bid is being placed, nothing here can be chosen. */
  busy: boolean
  /** The API's message, when it refused the bid. */
  refusal?: string
  onConfirm: () => void
  /** Back to the form, with the amount kept. */
  onEdit: () => void
}

/** What a bid will do, before it is placed (REQ-3 AC7 and AC10). */
export function BidReview({ lot, maximumCents, busy, refusal, onConfirm, onEdit }: Props) {
  const maximum = formatPrice(maximumCents)
  return (
    <Dialog title="Review bid" onClose={() => busy || onEdit()}>
      <p className={styles.quiet}>
        {lot.title} · Lot {lot.lot_number}
      </p>
      <dl className={styles.terms}>
        <div>
          <dt>Your maximum</dt>
          <dd className={styles.big}>{maximum}</dd>
        </div>
        <div>
          <dt>Current bid</dt>
          <dd className={styles.big}>{formatPrice(lot.price_cents)}</dd>
        </div>
      </dl>
      <dl className={styles.left}>
        <dt>Time left</dt>
        <dd>
          <Countdown endsAt={lot.ends_at} now={Date.parse(lot.now)} />
        </dd>
      </dl>
      <p className={styles.most}>The most you could pay is {maximum}.</p>
      <p className={styles.quiet}>Bids can&apos;t be withdrawn. Test mode: no real money moves.</p>
      {refusal && <Message kind="bad">{refusal}</Message>}
      <div className={styles.actions}>
        <Button kind="primary" busy={busy} onClick={onConfirm}>
          {busy ? 'Placing bid' : 'Confirm bid'}
        </Button>
        <Button disabled={busy} onClick={onEdit}>
          Edit bid
        </Button>
      </div>
    </Dialog>
  )
}
