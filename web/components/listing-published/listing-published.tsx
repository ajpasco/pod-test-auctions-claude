import { ButtonLink } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { Tag } from '@/components/tag/tag'
import type { PublishedOut } from '@/lib/api/generated/types.gen'
import { formatTime } from '@/lib/format'
import styles from './listing-published.module.css'

interface Props {
  listing: PublishedOut
  onClose: () => void
}

/** Tells the seller that their listing is public, with its lot number and status. */
export function ListingPublished({ listing, onClose }: Props) {
  const isLive = listing.status === 'live'
  return (
    // The status sits above the heading, as the mockup's s-published draws it (BUG-71), with no
    // close button: Escape and See my listings close it (BUG-272).
    <Dialog
      title="Your listing is published"
      closeButton={false}
      above={<Tag kind={isLive ? 'good' : 'plain'}>{isLive ? 'Live' : 'Scheduled'}</Tag>}
      onClose={onClose}
    >
      <p className={styles.lot}>
        {listing.title} · Lot {listing.lot_number} · {isLive ? 'Started' : 'Starts'}{' '}
        {formatTime(listing.starts_at)}
      </p>
      <div className={styles.actions}>
        <ButtonLink kind="primary" href="/my-listings">
          See my listings
        </ButtonLink>
      </div>
    </Dialog>
  )
}
