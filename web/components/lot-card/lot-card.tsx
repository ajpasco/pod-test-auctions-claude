'use client'

import Link from 'next/link'
import { LocalTime } from '@/components/admin-log/local-time'
import { Countdown } from '@/components/countdown/countdown'
import { useLive, useReconnecting } from '@/components/live-provider/live-provider'
import { WatchFailed, WatchHeart } from '@/components/watch-heart/watch-heart'
import type { LotCardOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './lot-card.module.css'

interface Props {
  lot: LotCardOut
  /** The server's time when it made the page. */
  now: number
}

const closed = { sold: 'Sold', unsold: 'Unsold', cancelled: 'Cancelled' }

/** What lies on the photo: a live lot's time left, a scheduled one's start or a closed one's status. */
function When({ lot, now }: Props) {
  if (lot.status === 'live') return <Countdown endsAt={lot.ends_at} now={now} />
  if (lot.status === 'scheduled') return <LocalTime time={lot.starts_at} />
  return closed[lot.status]
}

/** A lot in the catalog, whose price, bids and time change live. Choosing it anywhere but its
 * heart opens the lot over the page, which stays where it was. */
export function LotCard({ lot: first, now }: Props) {
  const lot = useLive(first)
  // Until the connection is back, a live lot's price is the last known one (REQ-5 AC2).
  const lastKnown = useReconnecting() && lot.status === 'live'
  const titleId = `lot-${lot.lot_number}`
  return (
    <article className={styles.card}>
      {/* Not fetched ahead: the price would be old by the time it is opened. */}
      <Link
        href={`/lots/${lot.lot_number}`}
        scroll={false}
        prefetch={false}
        className={styles.link}
        aria-labelledby={titleId}
      >
        {/* The widths of the catalog's 4, 3 and 2 columns. */}
        <img
          className={styles.photo}
          src={lot.photo.medium_url}
          srcSet={`${lot.photo.small_url} 400w, ${lot.photo.medium_url} 800w`}
          sizes="(max-width: 740px) 46vw, (max-width: 960px) 29vw, 305px"
          alt={lot.title}
        />
        <h2 id={titleId} className={styles.title}>
          {lot.title}
        </h2>
      </Link>
      {/* Over the photo but outside the link, whose name would otherwise change each second. */}
      <div className={styles.over}>
        <span className={styles.time}>
          <When lot={lot} now={now} />
        </span>
        <WatchHeart auctionId={lot.auction_id} title={lot.title} isWatched={lot.is_watched} place="card" />
      </div>
      <p className={styles.price}>
        {formatPrice(lot.price_cents)}{' '}
        <span>
          {lot.status === 'scheduled'
            ? 'Starting price'
            : `${lastKnown ? 'Last known · ' : ''}${lot.bid_count} ${lot.bid_count === 1 ? 'bid' : 'bids'}`}
        </span>
      </p>
      <WatchFailed auctionId={lot.auction_id} place="card" />
    </article>
  )
}
