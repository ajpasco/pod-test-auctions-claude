import { ButtonLink } from '@/components/button/button'
import { isChosen, isFiltered, type View, viewHref, viewTitle } from '@/components/catalog-controls/view'
import { EmptyState } from '@/components/empty-state/empty-state'
import { Icon } from '@/components/icon/icon'
import { LotCard } from '@/components/lot-card/lot-card'
import { Pager } from '@/components/pager/pager'
import type { LotsOut } from '@/lib/api/generated/types.gen'
import styles from './catalog.module.css'

interface Props {
  view: View
  /** The page of lots, which this and `CatalogHeading` both wait for. */
  found: Promise<LotsOut>
}

const clearFilters = (
  <ButtonLink href="/" scroll={false}>
    Clear filters
  </ButtonLink>
)

/** The view's name, or how many lots a filtered view holds. */
export async function CatalogHeading({ view, found }: Props) {
  if (!isFiltered(view)) return <CatalogTitle view={view} />
  const { total } = await found
  return (
    <h1 className={styles.title}>
      {total} {total === 1 ? 'auction' : 'auctions'}
    </h1>
  )
}

/** The view's name, while its lots load. "Live auctions" has the red live icon after it, which
 * says nothing more and is not read out (REQ-28 AC1). */
export function CatalogTitle({ view }: { view: View }) {
  return (
    <h1 className={styles.title}>
      <span>{viewTitle(view)}</span>
      {view.show === 'live' && <Icon name="live" />}
    </h1>
  )
}

/** Clear filters, on the heading's line of a filtered view that holds lots. With none, the empty
 * state has it. */
export async function CatalogClear({ view, found }: Props) {
  if (!isFiltered(view)) return null
  const { total } = await found
  return total > 0 ? clearFilters : null
}

/** One page of the view's lots. Show `CatalogLoading` until it is there. */
export async function Catalog({ view, found }: Props) {
  const { lots, page, pages, now } = await found
  if (lots.length === 0) {
    if (!isChosen(view)) return <EmptyState icon="clock" text="No live auctions right now." />
    return (
      <EmptyState icon="search" text="No auctions match. Try fewer words or another category.">
        {clearFilters}
      </EmptyState>
    )
  }
  return (
    <>
      <div className={styles.grid}>
        {lots.map((lot) => (
          <LotCard key={lot.auction_id} lot={lot} now={Date.parse(now)} />
        ))}
      </div>
      <Pager page={page} pages={pages} href={(to) => viewHref({ ...view, page: to })} />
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
