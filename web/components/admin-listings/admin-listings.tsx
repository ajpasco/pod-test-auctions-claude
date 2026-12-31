'use client'

import { useRouter } from 'next/navigation'
import { useId, useState } from 'react'
import { Button } from '@/components/button/button'
import { useLive, useReconnecting } from '@/components/live-provider/live-provider'
import { Message } from '@/components/message/message'
import { Pager } from '@/components/pager/pager'
import { ReasonDialog } from '@/components/reason-dialog/reason-dialog'
import { StatusTag } from '@/components/tag/status-tag'
import { removeListing } from '@/lib/api/admin-listings'
import type { AdminListingOut, AdminListingsOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './admin-listings.module.css'

interface Props {
  found: AdminListingsOut
  /** What was searched for, as typed. */
  search: string
  /** The session's, for removing. */
  csrfToken: string
}

/** Finds listings by title or lot number, and removes one with a reason (JRN-7). */
export function AdminListings({ found, search, csrfToken }: Props) {
  const router = useRouter()
  const searchId = useId()
  const [asking, setAsking] = useState<AdminListingOut>()
  const [removed, setRemoved] = useState<number>()
  const href = (page: number) =>
    `/admin/listings?${new URLSearchParams({ search, page: String(page) })}`

  return (
    <div className={styles.middle}>
      <h1>Listings</h1>
      {/* A plain search form: its address keeps the search, for Back and a reload. */}
      <form className={styles.search} action="/admin/listings" role="search">
        <label htmlFor={searchId} className={styles.label}>
          Title or lot number
        </label>
        <input
          id={searchId}
          className={styles.input}
          type="search"
          name="search"
          defaultValue={search}
          autoComplete="off"
        />
      </form>
      {removed !== undefined && (
        <Message kind="good">Lot {removed} is cancelled and recorded in its public log.</Message>
      )}
      {found.listings.length === 0 ? (
        <p className={styles.none}>
          {search.trim() ? `No listings match “${search.trim()}”.` : 'No listings yet.'}
        </p>
      ) : (
        <ul>
          {found.listings.map((listing) => (
            <Row key={listing.id} listing={listing} onAsk={() => setAsking(listing)} />
          ))}
        </ul>
      )}
      <Pager page={found.page} pages={found.pages} href={href} />
      {asking && (
        <RemoveDialog
          listing={asking}
          csrfToken={csrfToken}
          onDone={(lotNumber) => {
            setAsking(undefined)
            setRemoved(lotNumber)
            // The row shows it as Cancelled, read again from the API.
            router.refresh()
          }}
          onClose={() => setAsking(undefined)}
        />
      )}
    </div>
  )
}

/** One listing, whose price, bids and status change live, as My listings' do (REQ-5 AC1, BUG-223). */
function Row({ listing: first, onAsk }: { listing: AdminListingOut; onAsk: () => void }) {
  const listing = useLive(first)
  // Until the connection is back, a live lot's price is the last known one (REQ-5 AC2).
  const lastKnown = useReconnecting() && listing.status === 'live'
  return (
    <li className={styles.row}>
      {listing.photo ? (
        <img className={styles.photo} src={listing.photo.small_url} alt={`Photo of ${listing.title}`} />
      ) : (
        // Its place is kept, so the row lines up with the others.
        <span className={styles.photo} />
      )}
      <div className={styles.what}>
        <h2>
          {/* A whole page load: the lot's own address shows it over the catalog. */}
          <a href={`/lots/${listing.lot_number}`}>{listing.title}</a>
        </h2>
        <p>{describe(listing, lastKnown)}</p>
      </div>
      <div className={styles.end}>
        <StatusTag status={listing.status} />
        {(listing.status === 'live' || listing.status === 'scheduled') && (
          <Button kind="danger" onClick={onAsk}>
            Remove
          </Button>
        )}
      </div>
    </li>
  )
}

interface RemoveDialogProps {
  listing: AdminListingOut
  csrfToken: string
  onDone: (lotNumber: number) => void
  onClose: () => void
}

/**
 * "Remove this listing?", with the lot's live bid count, as its row shows it: a bid that arrives
 * while it is open is counted, and the bidders are named (REQ-11 AC1, BUG-223).
 */
function RemoveDialog({ listing: first, csrfToken, onDone, onClose }: RemoveDialogProps) {
  const listing = useLive(first)
  return (
    <ReasonDialog
      title="Remove this listing?"
      hint="Only admins see the reason, in the admin log, and it can’t be changed. The public log says “Removed by an admin”."
      confirm="Remove listing"
      keep="Keep listing"
      send={(reason) => removeListing(listing.id, reason, csrfToken)}
      onDone={(removed) => onDone(removed.lot_number)}
      onClose={onClose}
    >
      <p>
        {listing.title} has {bids(listing.bid_count)}. The auction will be cancelled, and{' '}
        {listing.bid_count > 0 ? 'the seller and bidders will get an email.' : 'the seller will get an email.'}
      </p>
    </ReasonDialog>
  )
}

function bids(count: number) {
  if (count === 0) return 'no bids'
  return `${count} ${count === 1 ? 'bid' : 'bids'}`
}

/** A cancelled lot has no price to speak of, as the mockup's a-removed shows. */
function describe(listing: AdminListingOut, lastKnown: boolean) {
  const parts = [`Lot ${listing.lot_number}`]
  if (lastKnown) parts.push('Last known')
  if (listing.status !== 'cancelled') parts.push(formatPrice(listing.price_cents))
  parts.push(bids(listing.bid_count), listing.seller_name)
  return parts.join(' · ')
}
