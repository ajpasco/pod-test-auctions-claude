'use client'

import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { Button } from '@/components/button/button'
import { Icon } from '@/components/icon/icon'
import { Message } from '@/components/message/message'
import { Pager } from '@/components/pager/pager'
import { ReasonDialog } from '@/components/reason-dialog/reason-dialog'
import { removeRating } from '@/lib/api/admin-ratings'
import type { AdminRatingOut, AdminRatingsOut } from '@/lib/api/generated/types.gen'
import { formatMonth } from '@/lib/format'
import styles from './remove-rating.module.css'

interface Props {
  /** A page of every rating the profile counts, with its writer. */
  found: AdminRatingsOut
  /** The profile's own address, for the other pages. */
  path: string
  /** The admin's session's, for the removal. */
  csrfToken: string
}

/**
 * For an admin only: each rating on a profile with its writer, with or without a comment, and
 * **Remove** beside it (docs/mockup.html#a-rating, #a-rating-remove; REQ-9 AC3, D-24). A rating
 * whose writer deleted their account names no one (REQ-15 AC3).
 */
export function RemoveRating({ found, path, csrfToken }: Props) {
  const router = useRouter()
  const [asking, setAsking] = useState<AdminRatingOut>()
  const [removed, setRemoved] = useState(false)
  return (
    <>
      {removed && <Message kind="good">The rating is removed.</Message>}
      {found.ratings.length > 0 && (
        // No heading, as a-rating draws it; the list keeps its name (BUG-265).
        <ul aria-label="Ratings">
          {found.ratings.map((rating) => (
            <li key={rating.id} className={styles.rating}>
              <div className={styles.what}>
                {rating.writer_name && <b>{rating.writer_name}</b>}
                {rating.comment && <p>{rating.comment}</p>}
              </div>
              <div className={styles.end}>
                <span className={styles.rate}>
                  <Icon name="star" />
                  <span className={styles.spoken}>Stars </span>
                  {rating.stars} · {formatMonth(rating.created_at.slice(0, 7))}
                </span>
                <Button kind="danger" onClick={() => setAsking(rating)}>
                  Remove
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
      <Pager page={found.page} pages={found.pages} href={(page) => `${path}?page=${page}`} />
      {asking && (
        <ReasonDialog
          title="Remove this rating?"
          hint="The admin log can’t be changed."
          confirm="Remove rating"
          keep="Keep rating"
          send={(reason) => removeRating(asking.id, reason, csrfToken)}
          onDone={() => {
            setAsking(undefined)
            setRemoved(true)
            router.refresh()
          }}
          onClose={() => setAsking(undefined)}
        >
          <p>It will leave the profile and the average. The removal is logged.</p>
        </ReasonDialog>
      )}
    </>
  )
}
