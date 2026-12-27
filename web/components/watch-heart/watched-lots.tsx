'use client'

import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { useReconnecting } from '@/components/live-provider/live-provider'
import { Reconnecting } from '@/components/live-provider/reconnecting'
import { LotCard } from '@/components/lot-card/lot-card'
import { Pager } from '@/components/pager/pager'
import type { WatchesOut } from '@/lib/api/generated/types.gen'
import { useStillWatched } from './watch-store'
import styles from './watched-lots.module.css'

/** The address of a page of the Watchlist. */
const pageAddress = (page: number) => (page === 1 ? '/watchlist' : `/watchlist?page=${page}`)

/** One page of the Watchlist's lots, 24 a page, each followed live (REQ-21 AC2). One the person
 * stops watching leaves the list at once, and comes back if that does not go through. */
export function WatchedLots({ watches }: { watches: WatchesOut }) {
  const stillWatched = useStillWatched(watches.lots)
  const lots = watches.lots.filter((lot) => stillWatched.has(lot.auction_id))
  // The empty state is for a person who watches nothing, not for an empty page of a longer list.
  const total = watches.total - (watches.lots.length - lots.length)
  // While the connection is down, the cards mark their prices as the last known (REQ-5 AC2).
  const reconnecting = useReconnecting() && lots.some((lot) => lot.status === 'live')
  return (
    <>
      <h1 className={styles.title}>Watchlist</h1>
      {reconnecting && <Reconnecting />}
      {total === 0 ? (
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
      <Pager page={watches.page ?? 1} pages={watches.pages} href={pageAddress} />
    </>
  )
}
