import { headers } from 'next/headers'
import { EmptyState } from '@/components/empty-state/empty-state'
import { LotCard } from '@/components/lot-card/lot-card'
import { Pager } from '@/components/pager/pager'
import { getLots } from '@/lib/api/lots'
import { env } from '@/lib/env'
import styles from './catalog.module.css'

/** One page of the live lots, ending soonest first. Show `CatalogLoading` until it is there. */
export async function Catalog({ page }: { page: number }) {
  const cookie = (await headers()).get('cookie') ?? ''
  const found = await getLots(env().API_INTERNAL_URL, cookie, page)
  if (found.lots.length === 0) return <EmptyState icon="clock" text="No live auctions right now." />
  const now = Date.parse(found.now)
  return (
    <>
      <div className={styles.grid}>
        {found.lots.map((lot) => (
          <LotCard key={lot.auction_id} lot={lot} now={now} />
        ))}
      </div>
      <Pager page={found.page} pages={found.pages} href={(to) => `/?page=${to}`} />
    </>
  )
}

/** Placeholder cards, in place of a catalog that is still loading. Not a `status`: that is for the
 * page's own news, such as a confirmed email, and a busy one is not read out anyway. */
export function CatalogLoading() {
  return (
    <div className={styles.grid} role="group" aria-busy="true" aria-label="Loading auctions">
      {Array.from({ length: 4 }, (_, index) => (
        <div key={index}>
          <div className={styles.photo} />
          <div className={styles.line} />
          <div className={styles.line} />
        </div>
      ))}
    </div>
  )
}
