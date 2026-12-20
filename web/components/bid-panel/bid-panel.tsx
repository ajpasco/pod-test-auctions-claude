import { ButtonLink } from '@/components/button/button'
import { ConfirmEmailNotice } from '@/components/confirm-email/confirm-email-notice'
import { Message } from '@/components/message/message'
import type { LotOut, SessionOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'

interface Props {
  lot: LotOut
  /** Null for a visitor. */
  session: SessionOut | null
}

/** Where a lot's bidding is: what this person can do about it now. */
export function BidPanel({ lot, session }: Props) {
  if (lot.status === 'scheduled') {
    return <Message icon="clock">Bidding opens when the auction starts.</Message>
  }
  // STR-32 shows a closed lot's result here.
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
  if (!session.email_confirmed) return <ConfirmEmailNotice csrfToken={session.csrf_token} />
  // STR-25 puts the form here.
  return <Message>The next bid must be {formatPrice(lot.viewer.minimum_cents)} or more.</Message>
}
