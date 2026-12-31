'use client'

import { Countdown } from '@/components/countdown/countdown'
import { useLive, useReconnecting } from '@/components/live-provider/live-provider'
import { Reconnecting } from '@/components/live-provider/reconnecting'
import { Pager } from '@/components/pager/pager'
import { StatusTag } from '@/components/tag/status-tag'
import type { ProfileListingOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { listingsPage } from './listings-page'
import styles from './profile.module.css'

interface Props {
  listings: ProfileListingOut[]
  /** When the server read them. */
  now: number
  page: number
  pages: number
  /** Every listing on every page. */
  total: number
  /** The profile's own address. */
  path: string
}

/** One page of a profile's listings, 24 a page, each following its lot live (REQ-21 AC1). */
export function ProfileListings({ listings, now, page, pages, total, path }: Props) {
  const reconnecting = useReconnecting() && listings.some((listing) => listing.status === 'live')
  return (
    <section aria-labelledby="listings">
      <h2 id="listings" className={styles.caption}>
        Listings
      </h2>
      {reconnecting && <Reconnecting />}
      {total === 0 ? (
        <p className={styles.none}>No listings yet.</p>
      ) : (
        <ul aria-labelledby="listings">
          {listings.map((listing) => (
            <Row key={listing.lot_number} listing={listing} now={now} />
          ))}
        </ul>
      )}
      <Pager page={page} pages={pages} href={(to) => listingsPage(path, to)} />
    </section>
  )
}

/** One listing, whose price, bids, status and time left change live (REQ-5 AC1). */
function Row({ listing: first, now }: { listing: ProfileListingOut; now: number }) {
  const listing = useLive(first)
  const live = listing.status === 'live'
  // Until the connection is back, a live lot's price is the last known one (REQ-5 AC2).
  const lastKnown = useReconnecting() && live
  return (
    <li className={styles.listing}>
      <img src={listing.photo.small_url} alt={`Photo of ${listing.title}`} />
      <div className={styles.what}>
        <h3>
          {/* Not a `Link`: the lot opens over the catalog, which this page is not. */}
          <a href={`/lots/${listing.lot_number}`}>{listing.title}</a>
        </h3>
        <p>
          {lastKnown && 'Last known · '}
          {formatPrice(listing.price_cents)} · {listing.bid_count} {listing.bid_count === 1 ? 'bid' : 'bids'}
          {live && (
            <>
              {' · '}
              <Countdown endsAt={listing.ends_at} now={now} /> left
            </>
          )}
        </p>
      </div>
      <StatusTag status={listing.status} />
    </li>
  )
}
