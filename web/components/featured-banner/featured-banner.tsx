'use client'

import { useState } from 'react'
import { ButtonLink } from '@/components/button/button'
import { IconButton } from '@/components/button/icon-button'
import { Countdown } from '@/components/countdown/countdown'
import { useLive } from '@/components/live-provider/live-provider'
import { WatchFailed, WatchHeart } from '@/components/watch-heart/watch-heart'
import type { FeaturedOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import styles from './featured-banner.module.css'

/** The live lots with the most bids, one at a time, with previous and next going round. */
export function FeaturedBanner({ featured }: { featured: FeaturedOut }) {
  const [shown, setShown] = useState(0)
  const { lots } = featured
  // The list can get shorter while the index is kept, as after a change of sort (BUG-114).
  const at = shown % lots.length
  const lot = useLive(lots[at])
  const move = (by: number) => setShown((was) => (was + by + lots.length) % lots.length)
  return (
    <section className={styles.banner} aria-label="Featured auctions">
      <div className={styles.art}>
        {/* The banner's width: the page less its side margins, and the whole screen at 670 pixels and
            below. The same files for both, so each is fetched once. */}
        <img
          className={styles.fill}
          src={lot.photo.medium_url}
          srcSet={`${lot.photo.medium_url} 800w, ${lot.photo.large_url} 1600w`}
          sizes="(max-width: 670px) 100vw, 90vw"
          alt=""
          aria-hidden="true"
        />
        <img
          className={styles.photo}
          src={lot.photo.medium_url}
          srcSet={`${lot.photo.medium_url} 800w, ${lot.photo.large_url} 1600w`}
          sizes="(max-width: 670px) 100vw, 90vw"
          alt={lot.title}
        />
      </div>
      <div className={styles.copy}>
        <p className={styles.label}>Featured auction</p>
        <h2 className={styles.title}>{lot.title}</h2>
        <dl className={styles.numbers}>
          <div>
            <dt>Current bid</dt>
            <dd>{formatPrice(lot.price_cents)}</dd>
          </div>
          <div>
            <dt>Ends in</dt>
            <dd>
              <Countdown endsAt={lot.ends_at} now={Date.parse(featured.now)} onNight />
            </dd>
          </div>
        </dl>
        {/* Not fetched ahead: the price would be old by the time it is opened. */}
        <div className={styles.actions}>
          <ButtonLink kind="primary" href={`/lots/${lot.lot_number}`} scroll={false} prefetch={false}>
            View auction
          </ButtonLink>
          {/* Keyed, so a sign-in question asked for one lot goes with it. */}
          <WatchHeart
            key={lot.auction_id}
            auctionId={lot.auction_id}
            title={lot.title}
            isWatched={lot.is_watched}
            place="banner"
          />
        </div>
        <WatchFailed auctionId={lot.auction_id} place="banner" />
      </div>
      {lots.length > 1 && (
        <>
          <div className={styles.dots} aria-hidden="true" data-testid="featured-dots">
            {lots.map((each, index) => (
              <span key={each.auction_id} className={index === at ? styles.current : undefined} />
            ))}
          </div>
          <p className={styles.hidden} aria-live="polite">
            {`${at + 1} of ${lots.length}`}
          </p>
          <div className={styles.arrows}>
            <IconButton icon="left" label="Previous featured auction" onClick={() => move(-1)} />
            <IconButton icon="right" label="Next featured auction" onClick={() => move(1)} />
          </div>
        </>
      )}
    </section>
  )
}
