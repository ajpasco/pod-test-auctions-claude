'use client'

import { type FormEvent, type ReactNode, useState } from 'react'
import { Button } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { bidCount, priceLabel, TimeLeft, useLiveLot } from '@/components/bid-receipt/live-lot'
import { TextField } from '@/components/field/field'
import { Reconnecting } from '@/components/live-provider/reconnecting'
import { Message } from '@/components/message/message'
import { HIGHEST_CENTS } from '@/lib/api/bids'
import type { LotOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { toCents } from '@/components/bid-form/amount'
import styles from './bid-refused.module.css'

interface MovedProps {
  /** The lot as it is now, read again when it changes, with the bidder's own minimum. */
  lot: LotOut
  /** The maximum that was refused, kept in the field. */
  maximumCents: number
  /** The API's range when it refused, with the new minimum. */
  message: string
  /** A maximum in the new range, to review. */
  onReview: (maximumCents: number) => void
  onClose: () => void
  /** The way to report the refusal, when the API gave one (REQ-18). */
  report?: ReactNode
}

/** The price passed the maximum before it was confirmed (REQ-3). Nothing was placed. The lot's
 * price, bid count and time left go on changing while it is open (REQ-5, STR-61), and so does the
 * range: another bid moves it on, never back (REQ-21 AC4). */
export function BidMoved({ lot: given, maximumCents, message, onReview, onClose, report }: MovedProps) {
  const { lot, lastKnown } = useLiveLot(given)
  const [typed, setTyped] = useState(() => formatPrice(maximumCents))
  const minimum = given.viewer?.minimum_cents ?? 0
  // The API's own message, until another bid moves the minimum on.
  const [refusedAt] = useState(minimum)
  const range =
    minimum === refusedAt ? message : `Enter ${formatPrice(minimum)} to ${formatPrice(HIGHEST_CENTS)}.`

  function review(event: FormEvent) {
    event.preventDefault()
    const cents = toCents(typed)
    if (cents === null || cents < minimum || cents > HIGHEST_CENTS) return
    onReview(cents)
  }

  return (
    <Dialog title="The price has moved" onClose={onClose}>
      <p className={styles.quiet}>
        {lot.title} · {priceLabel(lot, lastKnown)} {formatPrice(lot.price_cents)} · {bidCount(lot.bid_count)}
      </p>
      {lastKnown && <Reconnecting />}
      <dl className={styles.pairs}>
        <TimeLeft lot={lot} lastKnown={lastKnown} />
      </dl>
      <form onSubmit={review} noValidate>
        <TextField
          label="Your maximum"
          inputMode="decimal"
          autoComplete="off"
          value={typed}
          onChange={(event) => setTyped(event.target.value)}
          error={range}
        />
        <div className={styles.actions}>
          <Button kind="primary" type="submit">
            Review bid
          </Button>
        </div>
      </form>
      {report}
    </Dialog>
  )
}

interface EndedProps {
  /** The lot, as the page has it. */
  lot: LotOut
  maximumCents: number
  /** Back to the lot, which shows how it ended. */
  onClose: () => void
  /** The way to report the refusal, when the API gave one (REQ-18). */
  report?: ReactNode
}

/** The auction ended before the bid was confirmed (REQ-4). Nothing was placed. The lot's price,
 * bid count and end follow the lot while it is open (REQ-5, STR-61). */
export function BidEnded({ lot: given, maximumCents, onClose, report }: EndedProps) {
  const { lot, lastKnown } = useLiveLot(given)
  return (
    <Dialog title="Bid not accepted" onClose={onClose}>
      <Message kind="bad" icon="clock">
        This auction has ended.
      </Message>
      <p className={styles.quiet}>
        Your {formatPrice(maximumCents)} maximum was not placed, so there is no receipt.
      </p>
      {lastKnown && <Reconnecting />}
      <dl className={styles.pairs}>
        <div>
          <dt>{priceLabel(lot, lastKnown)}</dt>
          <dd>
            {formatPrice(lot.price_cents)} · {bidCount(lot.bid_count)}
          </dd>
        </div>
        <TimeLeft lot={lot} lastKnown={lastKnown} />
      </dl>
      <div className={styles.actions}>
        <Button kind="primary" onClick={onClose}>
          View result
        </Button>
      </div>
      {report}
    </Dialog>
  )
}
