'use client'

import { LocalTime } from '@/components/admin-log/local-time'
import { ButtonLink } from '@/components/button/button'
import { CancelListing } from '@/components/cancel-listing/cancel-listing'
import { Countdown } from '@/components/countdown/countdown'
import { EmptyState } from '@/components/empty-state/empty-state'
import { useLive, useReconnecting } from '@/components/live-provider/live-provider'
import { Reconnecting } from '@/components/live-provider/reconnecting'
import { Pager } from '@/components/pager/pager'
import { StatusTag } from '@/components/tag/status-tag'
import type { MyListingOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './my-listings.module.css'

const payments = {
  awaiting_payment: 'Awaiting payment',
  paid: 'Paid',
  unpaid: 'Unpaid',
} satisfies Record<NonNullable<MyListingOut['order_status']>, string>

interface Props {
  listings: MyListingOut[]
  /** When the server read them. */
  now: number
  page: number
  pages: number
  /** Every listing on every page. */
  total: number
  /** The session's, for cancelling. */
  csrfToken: string
}

/** The address of a page of My listings. */
const pageAddress = (page: number) => (page === 1 ? '/my-listings' : `/my-listings?page=${page}`)

/** One page of the listings a seller published, 24 a page, or the way to a first one (REQ-2 AC6,
 * REQ-21 AC2). */
export function MyListings({ listings, now, page, pages, total, csrfToken }: Props) {
  const reconnecting = useReconnecting() && listings.some((listing) => listing.status === 'live')
  const sell = (
    <ButtonLink kind="primary" href="/sell">
      Sell an item
    </ButtonLink>
  )
  return (
    <div className={styles.middle}>
      <div className={styles.bar}>
        <h1>My listings</h1>
        {total > 0 && sell}
      </div>
      {reconnecting && <Reconnecting />}
      {total === 0 ? (
        <EmptyState icon="plus" text="You haven't listed anything yet.">
          {sell}
        </EmptyState>
      ) : (
        <ul>
          {listings.map((listing) => (
            <Row key={listing.id} listing={listing} now={now} csrfToken={csrfToken} />
          ))}
        </ul>
      )}
      <Pager page={page} pages={pages} href={pageAddress} />
    </div>
  )
}

/** One listing, whose price, bids, status and time left change live (REQ-5 AC1). */
function Row({
  listing: first,
  now,
  csrfToken,
}: {
  listing: MyListingOut
  now: number
  csrfToken: string
}) {
  const listing = useLive(first)
  // Until the connection is back, a live lot's price is the last known one (REQ-5 AC2).
  const lastKnown = useReconnecting() && listing.status === 'live'
  // A Scheduled listing shows no bid count (REQ-2 AC6, BUG-82), nor once it opens on this page,
  // until its first bid.
  const showsBids = listing.status !== 'scheduled' && !(first.status === 'scheduled' && listing.bid_count === 0)
  return (
    <li className={styles.row}>
      <img src={listing.photo.small_url} alt={`Photo of ${listing.title}`} />
      <div className={styles.what}>
        <h2>
          {/* Not a `Link`: it would open the lot over nothing, because this page's layout is
              not the catalog's. */}
          <a href={`/lots/${listing.lot_number}`}>{listing.title}</a>
        </h2>
        {/* A Scheduled listing shows no bid count (REQ-2 AC6, BUG-82). */}
        <p>
          {lastKnown && 'Last known · '}
          {formatPrice(listing.price_cents)}
          {showsBids && ` · ${listing.bid_count} ${listing.bid_count === 1 ? 'bid' : 'bids'}`}
          <When listing={listing} now={now} />
        </p>
      </div>
      <div className={styles.end}>
        <StatusTag status={listing.status} />
        {listing.order_id !== null && <ButtonLink href={`/orders/${listing.order_id}`}>Order</ButtonLink>}
        {listing.can_change && (
          <>
            <ButtonLink href={`/my-listings/${listing.id}/edit`}>Edit</ButtonLink>
            <CancelListing
              id={listing.id}
              title={listing.title}
              lotNumber={listing.lot_number}
              csrfToken={csrfToken}
            />
          </>
        )}
      </div>
    </li>
  )
}

/** The time left of a live lot, the start of a scheduled one and the payment of a sold one. */
function When({ listing, now }: { listing: MyListingOut; now: number }) {
  if (listing.status === 'live') {
    return (
      <>
        {' · '}
        <Countdown endsAt={listing.ends_at} now={now} /> left
      </>
    )
  }
  if (listing.status === 'scheduled') {
    return (
      <>
        {' · starts '}
        {/* The time and its zone on one line, on a phone too (BUG-82). */}
        <span className={styles.time}>
          <LocalTime time={listing.starts_at} />
        </span>
      </>
    )
  }
  return listing.order_status && ` · ${payments[listing.order_status]}`
}
