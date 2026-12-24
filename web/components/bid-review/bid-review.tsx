'use client'

import type { ReactNode } from 'react'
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
  lot: LotOut
  maximumCents: number
  /** While the bid is being placed, nothing here can be chosen. */
  busy: boolean
  /** While the live connection is down, the bid cannot be confirmed. */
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
}: Props) {
  const maximum = formatPrice(maximumCents)
  const viewer = lot.viewer
  const isLeading = viewer?.standing === 'leading'
  // A leader whose maximum holds the price down may move it by raising (REQ-3).
  const mayAdd = isLeading ? viewer?.raise_may_add_cents : null
  const whole = !refusal
  return (
    <Dialog title="Review bid" onClose={() => busy || onEdit()}>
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
            <dt>Current bid</dt>
            <dd className={styles.big}>{formatPrice(lot.price_cents)}</dd>
          </div>
        </dl>
      )}
      {whole && (
        <>
          <dl className={styles.left}>
            <dt>Time left</dt>
            <dd>
              <Countdown endsAt={lot.ends_at} now={Date.parse(lot.now)} />
            </dd>
          </dl>
          {mayAdd != null && viewer?.maximum_cents != null && (
            <div className={styles.warning}>
              <Message kind="warning">
                Your last maximum, {formatPrice(viewer.maximum_cents)}, is holding the price down.
                Raising it may move the price up by as much as {formatPrice(mayAdd)}.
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
        <Button kind="primary" busy={busy} disabled={reconnecting && !busy} onClick={onConfirm}>
          {busy ? 'Placing bid' : 'Confirm bid'}
        </Button>
        <Button disabled={busy} onClick={onEdit}>
          Edit bid
        </Button>
      </div>
      {report}
    </Dialog>
  )
}
