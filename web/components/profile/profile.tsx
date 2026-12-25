import type { ReactNode } from 'react'
import { Icon } from '@/components/icon/icon'
import { StatusTag } from '@/components/tag/status-tag'
import type { ProfileOut } from '@/lib/api/generated/types.gen'
import { formatMonth, formatPrice, formatStars } from '@/lib/format'
import styles from './profile.module.css'

const count = (number: number, one: string, many: string) => `${number} ${number === 1 ? one : many}`

/**
 * What everyone can see of an account: ratings, comments and listings. The API sends the unpaid
 * count to an admin only (REQ-8 AC4). An admin's `ratings` list every rating with its writer in
 * place of the comments (D-24).
 */
export function Profile({ profile, ratings }: { profile: ProfileOut; ratings?: ReactNode }) {
  const unpaid =
    profile.unpaid_order_count == null
      ? null
      : count(profile.unpaid_order_count, 'unpaid order', 'unpaid orders')
  const initials = profile.display_name
    .split(' ')
    .slice(0, 2)
    .map((word) => word.charAt(0))
    .join('')
  return (
    <div className={styles.middle}>
      <div className={styles.who}>
        <span className={styles.avatar} aria-hidden="true">
          {initials}
        </span>
        <div>
          <h1>{profile.display_name}</h1>
          {profile.average_stars === null ? (
            <>
              <p className={styles.rate}>No ratings yet.</p>
              {unpaid && <p className={styles.rate}>{unpaid}</p>}
            </>
          ) : (
            <p className={styles.rate}>
              <Icon name="star" />
              <span className={styles.spoken}>Average rating </span>
              {formatStars(profile.average_stars)} ·{' '}
              {count(profile.rating_count, 'rating', 'ratings')}
              {unpaid && ` · ${unpaid}`}
            </p>
          )}
        </div>
      </div>
      {ratings ?? (profile.comments.length > 0 && (
        <>
          <h2 id="comments">Latest comments</h2>
          <ul aria-labelledby="comments">
            {profile.comments.map((comment, place) => (
              <li key={place} className={styles.comment}>
                <div>
                  <p>{comment.comment}</p>
                </div>
                <span className={styles.rate}>
                  <Icon name="star" />
                  <span className={styles.spoken}>Stars </span>
                  {comment.stars} · {formatMonth(comment.month)}
                </span>
              </li>
            ))}
          </ul>
        </>
      ))}
      <h2 id="listings">Listings</h2>
      {profile.listings.length === 0 ? (
        <p className={styles.none}>No listings yet.</p>
      ) : (
        <ul aria-labelledby="listings">
          {profile.listings.map((listing) => (
            <li key={listing.lot_number} className={styles.listing}>
              <img src={listing.photo.small_url} alt={`Photo of ${listing.title}`} />
              <div className={styles.what}>
                <h3>
                  {/* Not a `Link`: the lot opens over the catalog, which this page is not. */}
                  <a href={`/lots/${listing.lot_number}`}>{listing.title}</a>
                </h3>
                <p>
                  {formatPrice(listing.price_cents)} ·{' '}
                  {count(listing.bid_count, 'bid', 'bids')}
                </p>
              </div>
              <StatusTag status={listing.status} />
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
