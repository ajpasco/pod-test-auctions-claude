import { Countdown } from '@/components/countdown/countdown'
import type { LotCardOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './lot-card.module.css'

interface Props {
  lot: LotCardOut
  /** The server's time when it made the page. */
  now: number
}

/** A live lot in the catalog. */
export function LotCard({ lot, now }: Props) {
  return (
    <article>
      <div className={styles.photo}>
        {/* The widths of the catalog's 4, 3 and 2 columns. */}
        <img
          src={lot.photo.medium_url}
          srcSet={`${lot.photo.small_url} 400w, ${lot.photo.medium_url} 800w`}
          sizes="(max-width: 740px) 46vw, (max-width: 960px) 29vw, 305px"
          alt={lot.title}
        />
        <span className={styles.time}>
          <Countdown endsAt={lot.ends_at} now={now} />
        </span>
      </div>
      <h2 className={styles.title}>{lot.title}</h2>
      <p className={styles.price}>
        {formatPrice(lot.price_cents)}{' '}
        <span>
          {lot.bid_count} {lot.bid_count === 1 ? 'bid' : 'bids'}
        </span>
      </p>
    </article>
  )
}
