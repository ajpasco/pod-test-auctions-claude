'use client'

import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { BidForm } from '@/components/bid-form/bid-form'
import { BidReceipt } from '@/components/bid-receipt/bid-receipt'
import { ButtonLink } from '@/components/button/button'
import { SoldResult, UnsoldResult } from '@/components/closed-result/closed-result'
import { ConfirmEmailNotice } from '@/components/confirm-email/confirm-email-notice'
import { useOwnStanding } from '@/components/live-provider/live-provider'
import { Message } from '@/components/message/message'
import type { BidOut, LotOut, SessionOut } from '@/lib/api/generated/types.gen'
import { useCurrentLot } from './current-lot'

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

/**
 * Where a lot's bidding is, and the receipt of a bid just placed. The receipt stays open when the
 * lot closes, or loads again, under it (STR-61). Both follow the lot as it changes: another bid,
 * its start, its cancellation or its removal shows here as a reload would (REQ-5 AC1).
 */
export function BidPanel({ lot: first, session, reconnecting = false }: Props) {
  const router = useRouter()
  const [receipt, setReceipt] = useState<BidOut>()
  const { lot, reload } = useCurrentLot(first, (now) => hasBidForm(now, session))
  return (
    <>
      <Bidding
        lot={lot}
        session={session}
        reconnecting={reconnecting}
        onReceipt={setReceipt}
        reload={reload}
      />
      {receipt && (
        <BidReceipt
          lot={lot}
          receipt={receipt}
          onDone={() => {
            // Back to the lot, which the API gives again with this bid in it.
            setReceipt(undefined)
            router.refresh()
          }}
        />
      )}
    </>
  )
}

/** Why no one can bid on the lot, whoever they are, or null while it is live. */
function closedMessage(lot: LotOut) {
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
  return null
}

/** Why this person can't bid on a live lot, or null when they can. */
function cannotBid(lot: LotOut, session: SessionOut | null) {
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
  return null
}

/** Whether the lot shows this person a bid form, open to bids or not. */
function hasBidForm(lot: LotOut, session: SessionOut | null) {
  return Boolean(session && lot.viewer && !cannotBid(lot, session))
}

/** What this person can do about the lot's bidding now. */
function Bidding({
  lot,
  session,
  reconnecting = false,
  onReceipt,
  reload,
}: Props & { onReceipt: (receipt: BidOut) => void; reload: () => Promise<LotOut | null> }) {
  const closed = closedMessage(lot)
  const person = cannotBid(lot, session)
  if (!session || !lot.viewer || person) return closed ?? person
  // The API refuses a late bid, and STR-32 closes the lot.
  const ended = Date.parse(lot.now) >= Date.parse(lot.ends_at) && (
    <Message icon="clock">This auction has ended.</Message>
  )
  // A bidder's form stays while the lot is not open to bids, in place of its message, so that a
  // review open when the lot starts, is cancelled or is removed stays open (BUG-389, BUG-168).
  return (
    <BidForm
      lot={lot}
      viewer={lot.viewer}
      csrfToken={session.csrf_token}
      reconnecting={reconnecting}
      closed={closed ?? (ended || undefined)}
      onReceipt={onReceipt}
      reload={reload}
    />
  )
}
