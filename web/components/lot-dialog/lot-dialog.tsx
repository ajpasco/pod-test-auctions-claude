'use client'

import { LocalTime, useLocalTime } from '@/components/admin-log/local-time'
import { BidPanel, BidStanding } from '@/components/bid-panel/bid-panel'
import { BidLog } from '@/components/bid-log/bid-log'
import { BidCount } from '@/components/bid-log/bid-count'
import { ClosedTerms, isClosed } from '@/components/closed-result/closed-result'
import { Countdown } from '@/components/countdown/countdown'
import { Dialog } from '@/components/dialog/dialog'
import { Icon } from '@/components/icon/icon'
import { useLive } from '@/components/live-provider/live-provider'
import { LotPhotos } from '@/components/lot-photos/lot-photos'
import { StatusTag } from '@/components/tag/status-tag'
import { WatchFailed, WatchHeart } from '@/components/watch-heart/watch-heart'
import type { LotOut, SessionOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './lot-dialog.module.css'
import { useClose } from './use-close'

interface Props {
  lot: LotOut
  /** Null for a visitor. */
  session: SessionOut | null
  closeTo?: string
}

/** A lot, over the catalog. Its price, bids, status and end change live. */
export function LotDialog({ lot: first, session, closeTo }: Props) {
  const lot = useLive(first)
  const close = useClose(closeTo)
  return (
    <Dialog size="lot" title={lot.title} onClose={close}>
      <div className={styles.lot}>
        <div className={styles.photo}>
          <LotPhotos photos={lot.photos} title={lot.title} />
          <WatchHeart auctionId={lot.auction_id} title={lot.title} isWatched={lot.is_watched} place="lot" />
        </div>
        <div className={styles.side}>
          <div className={styles.labels}>
            <StatusTag status={lot.status} />
            <span>
              Lot {lot.lot_number} · {lot.category}
            </span>
          </div>
          <WatchFailed auctionId={lot.auction_id} place="lot" />
          <h2 className={`${styles.title} ${lot.title.length > 40 ? styles.long : ''}`}>{lot.title}</h2>
          <p className={styles.quiet}>
            Sold by{' '}
            {lot.seller_id === null ? (
              lot.seller_name
            ) : (
              // Not a `Link`: the dialog's slot would stay open over the profile.
              <a className={styles.seller} href={`/profiles/${lot.seller_id}`}>
                {lot.seller_name}
              </a>
            )}
          </p>
          {/* The form and the viewer's own standing keep the lot as loaded: a live change would
              start the form again mid-review. STR-30 brings the viewer's live status. */}
          <BidStanding lot={first} />
          <dl className={styles.terms}>
            <div>
              <dt>{priceLabel(lot)}</dt>
              <dd className={styles.big}>{formatPrice(lot.price_cents)}</dd>
              {/* A cancelled lot shows its log inline instead, as the mockup's b-cancelled draws it. */}
              {(lot.status === 'live' || lot.status === 'sold') && (
                <dd>
                  <BidCount lot={lot} />
                </dd>
              )}
            </div>
            {lot.status === 'live' && (
              <div>
                <dt>Ends in</dt>
                <dd className={styles.big}>
                  <Countdown endsAt={lot.ends_at} now={Date.parse(lot.now)} />
                </dd>
                <dd className={styles.quiet}>
                  <LocalTime time={lot.ends_at} />
                </dd>
              </div>
            )}
            {isClosed(lot) && <ClosedTerms lot={lot} loaded={first} />}
            {lot.status === 'scheduled' && (
              <div>
                <dt>Starts</dt>
                <dd>
                  <Start time={lot.starts_at} />
                </dd>
              </div>
            )}
          </dl>
          {lot.status === 'live' && (
            <p className={styles.increment}>Bids rise by {formatPrice(lot.increment_cents)}.</p>
          )}
          <BidPanel lot={first} session={session} />
          {lot.status === 'cancelled' && (
            <BidLog auctionId={lot.auction_id} lotNumber={lot.lot_number} first={2} counts="entries" />
          )}
        </div>
        <div className={styles.text}>
          <p className={styles.description}>{lot.description}</p>
          <p className={styles.location}>
            <Icon name="pin" />
            {lot.location}
          </p>
        </div>
      </div>
    </Dialog>
  )
}

function priceLabel({ status, bid_count: bids }: LotOut) {
  if (bids === 0) return 'Starting price'
  if (status === 'sold') return 'Winning price'
  return status === 'live' ? 'Current bid' : 'Last price'
}

/** The day a lot starts, with the hour under it. */
function Start({ time }: { time: string }) {
  const [day, hour] = useLocalTime(time).split(', ')
  return (
    <time dateTime={time} className={styles.start}>
      <span className={styles.big}>{day}</span>
      <span className={styles.quiet}>{hour}</span>
    </time>
  )
}
