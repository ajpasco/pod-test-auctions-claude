'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, useId, useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { IconButton } from '@/components/button/icon-button'
import { BidReceipt } from '@/components/bid-receipt/bid-receipt'
import { BidReview } from '@/components/bid-review/bid-review'
import { Icon } from '@/components/icon/icon'
import { Message } from '@/components/message/message'
import { HIGHEST_CENTS, placeBid } from '@/lib/api/bids'
import type { BidOut, LotOut, LotViewerOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { stepDown, stepUp, toCents } from './amount'
import styles from './bid-form.module.css'

interface Props {
  lot: LotOut
  viewer: LotViewerOut
  /** The session's. */
  csrfToken: string
}

type Step =
  | { kind: 'form' }
  | { kind: 'review'; maximumCents: number; clientToken: string; busy: boolean; refusal?: string }
  | { kind: 'receipt'; receipt: BidOut }

/**
 * The maximum a bidder enters, its review and its receipt (REQ-3 AC8 to AC12). Only Confirm bid
 * sends it, and the receipt shows only once the API has taken it.
 */
export function BidForm({ lot, viewer, csrfToken }: Props) {
  const router = useRouter()
  const id = useId()
  const [typed, setTyped] = useState(() => formatPrice(viewer.suggested_cents))
  const [error, setError] = useState<string>()
  const [step, setStep] = useState<Step>({ kind: 'form' })
  // A second click can come before the first one's render.
  const sending = useRef(false)
  const isLeading = viewer.standing === 'leading'

  function review(event: FormEvent) {
    event.preventDefault()
    const cents = toCents(typed)
    if (cents === null || cents < viewer.minimum_cents || cents > HIGHEST_CENTS) {
      // A leader's range starts where the field was filled in, not a cent above their maximum.
      setError(`Enter ${formatPrice(viewer.suggested_cents)} to ${formatPrice(HIGHEST_CENTS)}.`)
      return
    }
    setError(undefined)
    // One token from review until a receipt, so that a retry places no second bid.
    setStep({ kind: 'review', maximumCents: cents, clientToken: crypto.randomUUID(), busy: false })
  }

  async function confirm() {
    if (step.kind !== 'review' || sending.current) return
    sending.current = true
    setStep({ ...step, busy: true, refusal: undefined })
    const answer = await placeBid(lot.auction_id, step.maximumCents, step.clientToken, csrfToken)
    sending.current = false
    // STR-26 gives each refusal its own screen.
    setStep(
      answer.ok
        ? { kind: 'receipt', receipt: answer.data }
        : { ...step, busy: false, refusal: answer.message },
    )
  }

  /** Back to the lot, which the API gives again with this bid in it. */
  function backToLot() {
    setStep({ kind: 'form' })
    router.refresh()
  }

  function move(by: (cents: number) => number, sign: 1 | -1) {
    const cents = toCents(typed) ?? viewer.suggested_cents
    setTyped(formatPrice(cents + sign * by(cents)))
  }

  const own =
    isLeading && viewer.maximum_cents !== null ? `Your maximum is ${formatPrice(viewer.maximum_cents)}.` : ''
  const standing = viewer.standing && (
    <p className={`${styles.standing} ${styles[viewer.standing]}`} role="status">
      <Icon name={isLeading ? 'check' : 'warn'} />
      {isLeading ? "You're winning" : "You've been outbid"}
    </p>
  )
  const base = toCents(typed) ?? viewer.suggested_cents
  const canBid = viewer.minimum_cents <= HIGHEST_CENTS
  const errorId = `${id}-error`
  const hintId = `${id}-hint`
  return (
    <>
      {canBid ? (
        <form className={styles.form} onSubmit={review} noValidate>
          {/* Where the bidder stands shares the label's line, so Review bid stays in view on a phone (BUG-1). */}
          <div className={styles.top}>
            <label htmlFor={id} className={styles.label}>
              {isLeading ? 'Raise your maximum' : 'Your maximum'}
            </label>
            {standing}
          </div>
          <div className={styles.money}>
            <IconButton
              icon="minus"
              label={`Lower by ${formatPrice(stepDown(base))}`}
              onClick={() => move(stepDown, -1)}
            />
            <input
              id={id}
              className={styles.control}
              inputMode="decimal"
              autoComplete="off"
              value={typed}
              onChange={(event) => setTyped(event.target.value)}
              aria-invalid={error ? true : undefined}
              aria-describedby={error ? `${errorId} ${hintId}` : hintId}
            />
            <IconButton
              icon="plus"
              label={`Raise by ${formatPrice(stepUp(base))}`}
              onClick={() => move(stepUp, 1)}
            />
          </div>
          {error && (
            <p id={errorId} className={styles.error}>
              <Icon name="warn" />
              {error}
            </p>
          )}
          <p id={hintId} className={styles.hint}>
            {isLeading
              ? `${own} You can raise it, not lower it.`
              : `Enter ${formatPrice(viewer.suggested_cents)} or more. Only you can see your maximum until the close.`}
          </p>
          <div className={styles.actions}>
            <Button kind="primary" wide type="submit">
              Review bid
            </Button>
          </div>
        </form>
      ) : (
        <>
          {standing}
          {own && <p className={styles.hint}>{own}</p>}
          <Message kind="warning">
            {isLeading && viewer.maximum_cents === HIGHEST_CENTS
              ? 'Your maximum is already $1,000,000, the highest allowed.'
              : 'Bidding has reached the $1,000,000 limit, so no higher bid is possible.'}
          </Message>
        </>
      )}
      {step.kind === 'review' && (
        <BidReview
          lot={lot}
          maximumCents={step.maximumCents}
          busy={step.busy}
          refusal={step.refusal}
          onConfirm={confirm}
          onEdit={() => setStep({ kind: 'form' })}
        />
      )}
      {step.kind === 'receipt' && <BidReceipt title={lot.title} receipt={step.receipt} onDone={backToLot} />}
    </>
  )
}
