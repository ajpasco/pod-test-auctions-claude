import type { ReactNode } from 'react'
import { Icon } from '@/components/icon/icon'
import type { ProfileOut } from '@/lib/api/generated/types.gen'
import { formatMonth, formatStars } from '@/lib/format'
import { ProfileListings } from './profile-listings'
import styles from './profile.module.css'

interface Props {
  profile: ProfileOut
  /** When the server read it, for the time left. */
  now: number
  /** The page of listings, of how many, and how many listings there are. */
  page: number
  pages: number
  total: number
  ratings?: ReactNode
}

const count = (number: number, one: string, many: string) => `${number} ${number === 1 ? one : many}`

/**
 * What everyone can see of an account: ratings, comments and listings. The API sends the unpaid
 * count to an admin only (REQ-8 AC4). An admin's `ratings` list every rating with its writer in
 * place of the comments (D-24). The listings come 24 a page and follow their lots live (REQ-21 AC1).
 */
export function Profile({ profile, now, page, pages, total, ratings }: Props) {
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
          <h2 id="comments" className={styles.caption}>
            Latest comments
          </h2>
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
      <ProfileListings
        listings={profile.listings}
        now={now}
        page={page}
        pages={pages}
        total={total}
        path={`/profiles/${profile.account_id}`}
      />
    </div>
  )
}
