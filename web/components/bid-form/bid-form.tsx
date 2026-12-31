'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, type ReactNode, useId, useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { IconButton } from '@/components/button/icon-button'
import { BidEnded, BidMoved } from '@/components/bid-refused/bid-refused'
import { BidReview } from '@/components/bid-review/bid-review'
import { Icon, type IconName } from '@/components/icon/icon'
import { Message } from '@/components/message/message'
import { ReportRefusal } from '@/components/report-refusal/report-refusal'
import { HIGHEST_CENTS, placeBid } from '@/lib/api/bids'
import type { BidOut, LotOut, LotViewerOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { waitForReturn } from '@/lib/live'
import { stepDown, stepUp, toCents } from './amount'
import styles from './bid-form.module.css'

interface Props {
  /** The lot as it is now, with the viewer's own minimum, maximum and standing. */
  lot: LotOut
  viewer: LotViewerOut
  /** The session's. */
  csrfToken: string
  /** While the live connection is down, nothing is reviewed or sent, and the amount stays. */
  reconnecting?: boolean
  /**
   * Why the lot takes no bid now, shown in place of the form: it has not started, or it ended,
   * was cancelled or was removed. A review already open stays open (BUG-389, BUG-168).
   */
  closed?: ReactNode
  /** Told when the API accepts the bid, to show its receipt. */
  onReceipt: (receipt: BidOut) => void
  /** Reads the lot again now, and gives it, or null when the read failed. */
  reload: () => Promise<LotOut | null>
}

/** What a refusal needs to be reported: the address the API gave and when it was shown (REQ-18). */
interface Reportable {
  supportEmail?: string
  shownAt: string
}

type Step =
  | { kind: 'form' }
  | {
      kind: 'review'
      maximumCents: number
      busy: boolean
      refusal?: {
        message: string
        icon: IconName
        failed: boolean
        /** Nothing can be placed now, so the review only leads back to the lot. */
        final: boolean
        /** What the report says, which never names the maximum (REQ-18 AC4). */
        reported: string
      } & Reportable
      notice?: string
    }
  | ({ kind: 'moved'; maximumCents: number; message: string } & Reportable)
  | ({ kind: 'ended'; maximumCents: number; message: string } & Reportable)

/** Refusals that keep the review open, with the icon each is shown with. */
const icons: Record<string, IconName> = { too_many_bids: 'clock' }

/**
 * The words a report gives for a refusal whose message names the bidder's maximum: the body
 * leaves the maximum out (REQ-18 AC4, BUG-213). Others give the message as shown.
 */
const reportedAs: Record<string, string> = {
  maximum_already_highest: 'Your maximum is already the highest allowed.',
}

/** The amounts a bidder may enter now, from their own minimum (REQ-3 AC9). */
const rangeFrom = (minimumCents: number) =>
  `Enter ${formatPrice(minimumCents)} to ${formatPrice(HIGHEST_CENTS)}.`

/**
 * The maximum a bidder enters, its review and its receipt (REQ-3 AC8 to AC12). Only Confirm bid
 * sends it, and the receipt shows only once the API has taken it.
 */
export function BidForm({
  lot,
  viewer,
  csrfToken,
  reconnecting = false,
  closed,
  onReceipt,
  reload,
}: Props) {
  const router = useRouter()
  const id = useId()
  const [typed, setTyped] = useState(() => formatPrice(viewer.suggested_cents))
  // Until the bidder types or steps the amount, the field follows the lot's suggestion (BUG-152).
  const [following, setFollowing] = useState(true)
  const [suggested, setSuggested] = useState(viewer.suggested_cents)
  if (suggested !== viewer.suggested_cents) {
    setSuggested(viewer.suggested_cents)
    if (following) setTyped(formatPrice(viewer.suggested_cents))
  }
  // The range shown is the one checked now, so it follows the lot too.
  const [invalid, setInvalid] = useState(false)
  const [step, setStep] = useState<Step>({ kind: 'form' })
  // A second click can come before the first one's render.
  const sending = useRef(false)
  // One token from review until a receipt or a refusal. A failure keeps it, so that trying again,
  // even after Edit bid, gives the bid the API may already have taken, and never a second one.
  const clientToken = useRef<string | null>(null)
  const isLeading = viewer.standing === 'leading'

  function review(event: FormEvent) {
    event.preventDefault()
    if (reconnecting) return
    const cents = toCents(typed)
    if (cents === null || cents < viewer.minimum_cents || cents > HIGHEST_CENTS) {
      // From the minimum checked: a leader's starts a cent above their maximum (BUG-188).
      setInvalid(true)
      return
    }
    setInvalid(false)
    setStep({ kind: 'review', maximumCents: cents, busy: false })
  }

  async function confirm() {
    if (step.kind !== 'review' || sending.current || reconnecting) return
    sending.current = true
    setStep({ ...step, busy: true, refusal: undefined })
    clientToken.current ??= crypto.randomUUID()
    const { maximumCents } = step
    const answer = await placeBid(lot.auction_id, maximumCents, clientToken.current, csrfToken)
    // A failure has no code: the API may have taken the bid, so the token stays for the retry.
    if (answer.ok || answer.code) clientToken.current = null
    if (answer.ok && answer.data.maximum_cents !== maximumCents) {
      // The kept token gave back the bid taken before the answer was lost, not this amount
      // (BUG-183). Say so, and offer this amount as a new bid.
      sending.current = false
      const earlier = answer.data
      setStep({
        kind: 'review',
        maximumCents,
        busy: false,
        notice:
          `Your earlier bid, ${formatPrice(earlier.maximum_cents)}, was already placed as bid ` +
          `${earlier.bid_number}, so ${formatPrice(maximumCents)} was not placed. Confirm bid to ` +
          'place it as a new bid.',
      })
      return
    }
    if (answer.ok) {
      sending.current = false
      setStep({ kind: 'form' })
      // The next suggestion, above this bid, fills the field again.
      setFollowing(true)
      onReceipt(answer.data)
      return
    }
    if (answer.code === 'not_signed_in') {
      // An ended session is not a refusal: sign in again (REQ-18 AC3).
      router.push('/sign-in')
      return
    }
    const reportable = { supportEmail: answer.supportEmail, shownAt: new Date().toISOString() }
    if (answer.code === 'auction_ended') {
      sending.current = false
      setStep({ kind: 'ended', maximumCents, message: answer.message, ...reportable })
      return
    }
    if (answer.code === 'maximum_out_of_range') {
      // The lot as it is now, with this bidder's new minimum.
      const now = await reload()
      sending.current = false
      if (now?.viewer) {
        setStep({ kind: 'moved', maximumCents, message: answer.message, ...reportable })
        return
      }
    }
    sending.current = false
    setStep({
      kind: 'review',
      maximumCents,
      busy: false,
      refusal: {
        message: answer.message,
        icon: (answer.code && icons[answer.code]) || 'warn',
        failed: !answer.code,
        final: answer.code === 'auction_cancelled',
        reported: (answer.code && reportedAs[answer.code]) || answer.message,
        ...reportable,
      },
    })
  }

  /** The report for a refusal whose answer named the address, and nothing otherwise (rule 19). */
  function report(refused: Reportable | undefined, message: string) {
    if (!refused?.supportEmail) return undefined
    return (
      <ReportRefusal
        supportEmail={refused.supportEmail}
        lotNumber={lot.lot_number}
        title={lot.title}
        shownAt={refused.shownAt}
        message={message}
      />
    )
  }

  /** Back to the lot, which the API gives again with this bid in it. */
  function backToLot() {
    setStep({ kind: 'form' })
    router.refresh()
  }

  function type(amount: string) {
    setFollowing(false)
    setTyped(amount)
  }

  function move(by: (cents: number) => number, sign: 1 | -1) {
    const cents = toCents(typed) ?? viewer.suggested_cents
    type(formatPrice(cents + sign * by(cents)))
  }

  // Leading or outbid, a bidder sees their own maximum before the close (BUG-187).
  const own = viewer.maximum_cents !== null ? `Your maximum is ${formatPrice(viewer.maximum_cents)}.` : ''
  const error = invalid ? rangeFrom(viewer.minimum_cents) : undefined
  const base = toCents(typed) ?? viewer.suggested_cents
  const canBid = viewer.minimum_cents <= HIGHEST_CENTS
  const errorId = `${id}-error`
  const hintId = `${id}-hint`
  return (
    <>
      {closed ?? (own && <p className={styles.own}>{own}</p>)}
      {closed ? null : canBid ? (
        <form className={styles.form} onSubmit={review} noValidate>
          <label htmlFor={id} className={styles.label}>
            {isLeading ? 'Raise your maximum' : 'Your maximum'}
          </label>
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
              onChange={(event) => type(event.target.value)}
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
            {reconnecting
              ? waitForReturn
              : isLeading
              ? 'You can raise it, not lower it.'
              : `Enter ${formatPrice(viewer.suggested_cents)} or more. Only you can see your maximum until the close.`}
          </p>
          <div className={styles.actions}>
            <Button kind="primary" wide type="submit" disabled={reconnecting}>
              Review bid
            </Button>
          </div>
        </form>
      ) : (
        <Message kind="warning">
          {isLeading && viewer.maximum_cents === HIGHEST_CENTS
            ? 'Your maximum is already $1,000,000, the highest allowed.'
            : 'Bidding has reached the $1,000,000 limit, so no higher bid is possible.'}
        </Message>
      )}
      {step.kind === 'review' && (
        <BidReview
          lot={lot}
          maximumCents={step.maximumCents}
          busy={step.busy}
          reconnecting={reconnecting}
          refusal={step.refusal}
          report={report(step.refusal, step.refusal?.reported ?? '')}
          notice={step.notice}
          onConfirm={confirm}
          onEdit={() => setStep({ kind: 'form' })}
          onBack={step.refusal?.final ? backToLot : undefined}
        />
      )}
      {step.kind === 'moved' && (
        <BidMoved
          lot={lot}
          maximumCents={step.maximumCents}
          message={step.message}
          onReview={(cents) => {
            // Edit bid returns to the main form with this amount, not the refused one (BUG-116).
            type(formatPrice(cents))
            setStep({ kind: 'review', maximumCents: cents, busy: false })
          }}
          onClose={backToLot}
          report={report(step, `The price has moved. ${step.message}`)}
        />
      )}
      {step.kind === 'ended' && (
        <BidEnded
          lot={lot}
          maximumCents={step.maximumCents}
          onClose={backToLot}
          report={report(step, step.message)}
        />
      )}
    </>
  )
}
