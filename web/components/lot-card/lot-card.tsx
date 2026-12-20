import Link from 'next/link'
import { Countdown } from '@/components/countdown/countdown'
import type { LotCardOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './lot-card.module.css'

interface Props {
  lot: LotCardOut
  /** The server's time when it made the page. */
  now: number
}

/** A live lot in the catalog. Choosing it anywhere opens the lot over the page, which stays where it
 * was. */
export function LotCard({ lot, now }: Props) {
  return (
    <article className={styles.card}>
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
      <h2 className={styles.title}>
        {/* Not fetched ahead: the price would be old by the time it is opened. */}
        <Link href={`/lots/${lot.lot_number}`} scroll={false} prefetch={false}>
          {lot.title}
        </Link>
      </h2>
      <p className={styles.price}>
        {formatPrice(lot.price_cents)}{' '}
        <span>
          {lot.bid_count} {lot.bid_count === 1 ? 'bid' : 'bids'}
        </span>
      </p>
    </article>
  )
}
