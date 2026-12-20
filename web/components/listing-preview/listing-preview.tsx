'use client'

import { useState } from 'react'
import { Button } from '@/components/button/button'
import { IconButton } from '@/components/button/icon-button'
import { Dialog } from '@/components/dialog/dialog'
import { Icon } from '@/components/icon/icon'
import { Tag } from '@/components/tag/tag'
import type { DraftOut } from '@/lib/api/generated/types.gen'
import { formatPrice, formatTime } from '@/lib/format'
import styles from './listing-preview.module.css'

interface Props {
  /** A draft the API gave as a preview, so it has no gaps. */
  draft: DraftOut
  /** Goes back to the form. */
  onEdit: () => void
}

/** The lot as others will see it once it is published. */
export function ListingPreview({ draft, onEdit }: Props) {
  const [shown, setShown] = useState(0)
  const { title, photos, length_days: days, starts_at: start } = draft
  const move = (by: number) => setShown((shown + by + photos.length) % photos.length)
  return (
    <Dialog size="lot" title={`Preview of ${title}`} onClose={onEdit}>
      <div className={styles.lot}>
        <div className={styles.photo}>
          <img src={photos[shown]?.copies?.large_url} alt={`Photo ${shown + 1} of ${title}`} />
          {photos.length > 1 && (
            <>
              <span className={styles.count}>
                {shown + 1} of {photos.length}
              </span>
              <div className={styles.arrows}>
                <span>
                  <IconButton icon="left" label="Previous photo" onClick={() => move(-1)} />
                </span>
                <span>
                  <IconButton icon="right" label="Next photo" onClick={() => move(1)} />
                </span>
              </div>
            </>
          )}
        </div>
        <div className={styles.side}>
          <div className={styles.labels}>
            <Tag>Preview</Tag>
            <span>{draft.category}</span>
          </div>
          <h2 className={styles.title}>{title}</h2>
          <dl className={styles.terms}>
            <div>
              <dt>Starting price</dt>
              <dd>{formatPrice(draft.starting_price_cents ?? 0)}</dd>
            </div>
            <div>
              <dt>Length</dt>
              <dd>{days === 1 ? '1 day' : `${days} days`}</dd>
            </div>
          </dl>
          <p className={styles.start}>
            {start ? `Starts ${formatTime(start)}.` : 'Starts when you publish.'} You can edit or
            cancel until the first bid. Once it&apos;s live, the price and times are fixed.
          </p>
          <div className={styles.actions}>
            <Button onClick={onEdit}>Edit</Button>
          </div>
        </div>
        <div className={styles.text}>
          <p className={styles.description}>{draft.description}</p>
          <p className={styles.location}>
            <Icon name="pin" />
            {draft.location}
          </p>
        </div>
      </div>
    </Dialog>
  )
}
