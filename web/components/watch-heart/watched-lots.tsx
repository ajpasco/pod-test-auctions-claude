'use client'

import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { LotCard } from '@/components/lot-card/lot-card'
import type { WatchesOut } from '@/lib/api/generated/types.gen'
import { useStillWatched } from './watch-store'
import styles from './watched-lots.module.css'

/** The Watchlist page's lots. One the person stops watching leaves the list at once, and comes back
 * if that does not go through. */
export function WatchedLots({ watches }: { watches: WatchesOut }) {
  const stillWatched = useStillWatched(watches.lots)
  const lots = watches.lots.filter((lot) => stillWatched.has(lot.auction_id))
  return (
    <>
      <h1 className={styles.title}>Watchlist</h1>
      {lots.length === 0 ? (
        <EmptyState icon="heart" text="Nothing saved yet. Select the heart on a lot to watch it.">
          <ButtonLink kind="primary" href="/">
            See live auctions
          </ButtonLink>
        </EmptyState>
      ) : (
        <div className={styles.grid}>
          {lots.map((lot) => (
            <LotCard key={lot.auction_id} lot={lot} now={Date.parse(watches.now)} />
          ))}
        </div>
      )}
    </>
  )
}
