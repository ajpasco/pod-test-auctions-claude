'use client'

import type { ReactNode } from 'react'
import { LocalTime } from '@/components/admin-log/local-time'
import { Button } from '@/components/button/button'
import { Countdown } from '@/components/countdown/countdown'
import { Dialog } from '@/components/dialog/dialog'
import type { IconName } from '@/components/icon/icon'
import { Message } from '@/components/message/message'
import type { LotOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { waitForReturn } from '@/lib/live'
import styles from './bid-review.module.css'

interface Props {
  /** The lot as it is now: its price and end follow the live lot (REQ-3 AC10, REQ-5 AC1). */
  lot: LotOut
  maximumCents: number
  /** While the bid is being placed, nothing here can be chosen. */
  busy: boolean
  /**
   * While the live connection is down, the price and end are the last known ones, and the bid
   * cannot be confirmed (REQ-5 AC2).
   */
  reconnecting?: boolean
  /**
   * Why the last try placed nothing: the API's message, or the shared one for a failure. Either
   * shows the short review the mockup draws (`b-fast`, `b-failed`).
   */
  refusal?: { message: string; icon: IconName; failed: boolean }
  /** The way to report a refusal, when the API gave one (REQ-18). */
  report?: ReactNode
  /** Something to know before confirming, shown with the whole review. */
  notice?: string
  onConfirm: () => void
  /** Back to the form, with the amount kept. */
  onEdit: () => void
  /** When nothing can be placed now, as after a cancellation: back to the lot, in place of both. */
  onBack?: () => void
}

/** What a bid will do, before it is placed (REQ-3 AC7 and AC10). */
export function BidReview({
  lot,
  maximumCents,
  busy,
  reconnecting = false,
  refusal,
  report,
  notice,
  onConfirm,
  onEdit,
  onBack,
}: Props) {
  const maximum = formatPrice(maximumCents)
  const viewer = lot.viewer
  const isLeading = viewer?.standing === 'leading'
  // A leader at their own maximum may move the price by raising it (REQ-3 AC5).
  const mayAdd = isLeading ? viewer?.raise_may_add_cents : null
  const priceLabel = !reconnecting ? 'Current bid' : lot.bid_count === 0 ? 'Last known price' : 'Last known bid'
  const whole = !refusal
  return (
    <Dialog title="Review bid" onClose={() => busy || (onBack ?? onEdit)()}>
      <p className={styles.quiet}>
        {refusal && !refusal.failed ? `Your maximum ${maximum}` : lot.title} · Lot {lot.lot_number}
      </p>
      {(whole || refusal.failed) && (
        <dl className={styles.terms}>
          <div>
            <dt>{isLeading ? 'New maximum' : 'Your maximum'}</dt>
            <dd className={styles.big}>{maximum}</dd>
          </div>
          <div>
            <dt>{priceLabel}</dt>
            <dd className={styles.big}>{formatPrice(lot.price_cents)}</dd>
          </div>
        </dl>
      )}
      {whole && (
        <>
          <dl className={styles.left}>
            <dt>{reconnecting ? 'Last known end' : 'Time left'}</dt>
            <dd>
              {reconnecting ? (
                <LocalTime time={lot.ends_at} />
              ) : (
                <Countdown endsAt={lot.ends_at} now={Date.parse(lot.now)} />
              )}
            </dd>
          </dl>
          {mayAdd != null && (
            <div className={styles.warning}>
              <Message kind="warning">
                Raising your maximum may move the price up by as much as {formatPrice(mayAdd)}.
              </Message>
            </div>
          )}
          {notice && (
            <div className={styles.warning}>
              <Message kind="warning">{notice}</Message>
            </div>
          )}
          <p className={styles.most}>The most you could pay is {maximum}.</p>
          <p className={styles.quiet}>Bids can&apos;t be withdrawn. Test mode: no real money moves.</p>
        </>
      )}
      {reconnecting && !busy && (
        <Message kind="warning" icon="clock">
          {waitForReturn}
        </Message>
      )}
      {refusal && (
        <div className={styles.warning}>
          <Message kind="bad" icon={refusal.icon}>
            {refusal.message}
          </Message>
        </div>
      )}
      <div className={styles.actions}>
        {onBack ? (
          <Button kind="primary" onClick={onBack}>
            Back to lot
          </Button>
        ) : (
          <>
            <Button kind="primary" busy={busy} disabled={reconnecting && !busy} onClick={onConfirm}>
              {busy ? 'Placing bid' : 'Confirm bid'}
            </Button>
            <Button disabled={busy} onClick={onEdit}>
              Edit bid
            </Button>
          </>
        )}
      </div>
      {report}
    </Dialog>
  )
}
