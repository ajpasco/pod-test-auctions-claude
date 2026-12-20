import Link from 'next/link'
import { LocalTime } from '@/components/admin-log/local-time'
import { ButtonLink } from '@/components/button/button'
import { Countdown } from '@/components/countdown/countdown'
import { EmptyState } from '@/components/empty-state/empty-state'
import { Tag } from '@/components/tag/tag'
import type { MyListingOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './my-listings.module.css'

const tags = {
  scheduled: <Tag>Scheduled</Tag>,
  live: <Tag kind="good">Live</Tag>,
  sold: <Tag>Sold</Tag>,
  unsold: <Tag>Unsold</Tag>,
  cancelled: <Tag kind="bad">Cancelled</Tag>,
} satisfies Record<MyListingOut['status'], unknown>

const payments = {
  awaiting_payment: 'Awaiting payment',
  paid: 'Paid',
  unpaid: 'Unpaid',
} satisfies Record<NonNullable<MyListingOut['order_status']>, string>

interface Props {
  listings: MyListingOut[]
  /** When the server read them. */
  now: number
}

/** Every listing a seller published, or the way to a first one. */
export function MyListings({ listings, now }: Props) {
  const sell = (
    <ButtonLink kind="primary" href="/sell">
      Sell an item
    </ButtonLink>
  )
  return (
    <div className={styles.middle}>
      <div className={styles.bar}>
        <h1>My listings</h1>
        {listings.length > 0 && sell}
      </div>
      {listings.length === 0 ? (
        <EmptyState icon="plus" text="You haven't listed anything yet.">
          {sell}
        </EmptyState>
      ) : (
        <ul>
          {listings.map((listing) => (
            <li key={listing.id} className={styles.row}>
              <img src={listing.photo.small_url} alt={`Photo of ${listing.title}`} />
              <div className={styles.what}>
                <h2>
                  <Link href={`/lots/${listing.lot_number}`}>{listing.title}</Link>
                </h2>
                <p>
                  {formatPrice(listing.price_cents)} · {listing.bid_count}{' '}
                  {listing.bid_count === 1 ? 'bid' : 'bids'}
                  <When listing={listing} now={now} />
                </p>
              </div>
              {tags[listing.status]}
            </li>
          ))}
        </ul>
      )}
    </div>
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
        <LocalTime time={listing.starts_at} />
      </>
    )
  }
  return listing.order_status && ` · ${payments[listing.order_status]}`
}
