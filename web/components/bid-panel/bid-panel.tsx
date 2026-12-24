'use client'

import { BidForm } from '@/components/bid-form/bid-form'
import { ButtonLink } from '@/components/button/button'
import { SoldResult, UnsoldResult } from '@/components/closed-result/closed-result'
import { ConfirmEmailNotice } from '@/components/confirm-email/confirm-email-notice'
import { useOwnStanding } from '@/components/live-provider/live-provider'
import { Message } from '@/components/message/message'
import type { LotOut, SessionOut } from '@/lib/api/generated/types.gen'

interface Props {
  lot: LotOut
  /** Null for a visitor. */
  session: SessionOut | null
  /** While the live connection is down, bidding waits (REQ-5 AC2). */
  reconnecting?: boolean
}

/**
 * Where a bidder stands on a live lot, above its price (REQ-3 AC12), or that they won it. It
 * changes as soon as the live connection says so, without a reload (REQ-5 AC1).
 */
export function BidStanding({ lot }: { lot: LotOut }) {
  const live = useOwnStanding(lot.lot_number)
  if (lot.status === 'sold' && lot.viewer?.standing === 'won') {
    return <Message kind="good">You won</Message>
  }
  const standing = lot.status === 'live' ? (live ?? lot.viewer?.standing) : null
  if (standing === 'leading') return <Message kind="good">You&apos;re winning</Message>
  if (standing === 'outbid') return <Message kind="warning">You&apos;ve been outbid</Message>
  return null
}

/** Where a lot's bidding is: what this person can do about it now. */
export function BidPanel({ lot, session, reconnecting = false }: Props) {
  if (lot.status === 'scheduled') {
    return <Message icon="clock">Bidding opens when the auction starts.</Message>
  }
  // A sold lot's result sits with its price.
  if (lot.status === 'sold') return <SoldResult lot={lot} />
  if (lot.status === 'unsold') return <UnsoldResult lot={lot} />
  if (lot.status === 'cancelled' && lot.removed_by_admin) {
    return (
      <Message icon="lock">
        This auction was removed by an admin. No one won, and no payment is due.
      </Message>
    )
  }
  if (lot.status === 'cancelled') return <Message icon="lock">This auction was cancelled.</Message>
  if (lot.status !== 'live') return null
  if (!session || !lot.viewer) {
    return (
      <>
        <Message icon="lock">Sign in to bid or watch. Lotline is invite-only.</Message>
        <ButtonLink kind="primary" wide href="/sign-in">
          Sign in
        </ButtonLink>
      </>
    )
  }
  if (lot.viewer.is_seller) {
    return <Message icon="lock">You can&apos;t bid on your own listing.</Message>
  }
  // STR-49 suspends an account. The API refuses its bids too.
  if (session.is_suspended) {
    return (
      <Message kind="bad" icon="lock">
        Your account is suspended. You can&apos;t bid, sell or rate, but you can pay for lots
        you&apos;ve won.
      </Message>
    )
  }
  // No admin can create, change or delete a bid (REQ-11 AC2). The API refuses them too.
  if (session.is_admin) return <Message icon="lock">Admins can&apos;t bid.</Message>
  if (!session.email_confirmed) return <ConfirmEmailNotice csrfToken={session.csrf_token} />
  // The API refuses a late bid, and STR-32 closes the lot.
  if (Date.parse(lot.now) >= Date.parse(lot.ends_at)) {
    return <Message icon="clock">This auction has ended.</Message>
  }
  return (
    // A new answer from the API starts the field again from its new amount.
    <BidForm
      key={`${lot.bid_count} ${lot.viewer.suggested_cents}`}
      lot={lot}
      viewer={lot.viewer}
      csrfToken={session.csrf_token}
      reconnecting={reconnecting}
    />
  )
}
