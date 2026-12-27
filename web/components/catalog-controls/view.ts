import type { ReadLotsData } from '@/lib/api/generated/types.gen'
import { type Category, categories } from '@/lib/categories'

/** What the API takes to choose the lots. */
export type LotsQuery = NonNullable<ReadLotsData['query']>
type Show = NonNullable<LotsQuery['show']>
// The catalog's menu holds five sorts (REQ-28 AC2). `recently_closed` is Verify a bid's alone.
type Sort = Exclude<NonNullable<LotsQuery['sort']>, 'recently_closed'>

/** What is being browsed, as the page's address keeps it. Prices are in cents. */
export interface View {
  /** The words searched for, as typed. Empty for no search. */
  search: string
  show: Show
  /** Show was chosen in the Filters panel, even as Live, so it counts as one of its filters. */
  showChosen: boolean
  sort: Sort
  category: Category | null
  lowest: number | null
  highest: number | null
  page: number
}

export const shows = {
  live: 'Live',
  ending_soon: 'Ending soon',
  scheduled: 'Scheduled',
  closed: 'Closed',
} satisfies Record<Show, string>

export const sorts = {
  ending_soon: 'Ending soon',
  newest: 'Newest',
  most_bids: 'Most bids',
  lowest_price: 'Lowest price',
  highest_price: 'Highest price',
} satisfies Record<Sort, string>

const titles = {
  live: 'Live auctions',
  ending_soon: 'Ending soon',
  scheduled: 'Scheduled auctions',
  closed: 'Closed auctions',
} satisfies Record<Show, string>

export const firstView: View = {
  search: '',
  show: 'live',
  showChosen: false,
  sort: 'ending_soon',
  category: null,
  lowest: null,
  highest: null,
  page: 1,
}

/**
 * Typed dollars, such as 2600, $2,600 or 2,600.50, as cents. Null when empty, and the text itself
 * when it is not a price, so that the API can refuse it.
 */
export function cents(typed: string): number | string | null {
  const text = typed.trim()
  if (!text) return null
  const parts = /^\$?(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{1,2}))?$/.exec(text)
  if (!parts) return text
  const [, whole, part = ''] = parts
  return Number(whole.replaceAll(',', '')) * 100 + Number(part.padEnd(2, '0'))
}

type Params = Record<string, string | string[] | undefined>

const first = (value: string | string[] | undefined) => (Array.isArray(value) ? value[0] : value)
const oneOf = <Value extends string>(value: string | undefined, values: readonly Value[]) =>
  values.find((known) => known === value)

/** The longest search the API takes. A longer one in an address is cut, not refused (BUG-108). */
export const searchLength = 200

/** The view an address asks for. What it cannot read is left as it first is. */
export function readView(params: Params): View {
  const price = (name: string) => {
    const read = cents(first(params[name]) ?? '')
    return typeof read === 'number' ? read : null
  }
  const show = oneOf(first(params.show), Object.keys(shows) as Show[])
  return {
    search: (first(params.q) ?? '').trim().slice(0, searchLength).trim(),
    show: show ?? firstView.show,
    showChosen: show !== undefined,
    sort: oneOf(first(params.sort), Object.keys(sorts) as Sort[]) ?? firstView.sort,
    category: oneOf(first(params.category), categories) ?? null,
    lowest: price('lowest'),
    highest: price('highest'),
    // The API reads anything that is not a page number as the first page.
    page: Number(first(params.page) ?? 1),
  }
}

/** The view's address. It names only what differs from the first view. */
export function viewHref(view: View) {
  const params = new URLSearchParams()
  if (view.search.trim()) params.set('q', view.search.trim())
  if (view.show !== firstView.show || view.showChosen) params.set('show', view.show)
  if (view.sort !== firstView.sort) params.set('sort', view.sort)
  if (view.category) params.set('category', view.category)
  if (view.lowest !== null) params.set('lowest', String(view.lowest / 100))
  if (view.highest !== null) params.set('highest', String(view.highest / 100))
  if (view.page !== 1) params.set('page', String(view.page))
  const query = params.toString()
  return query ? `/?${query}` : '/'
}

export function lotsQuery(view: View): LotsQuery {
  return {
    search: view.search,
    show: view.show,
    sort: view.sort,
    category: view.category,
    lowest_price_cents: view.lowest,
    highest_price_cents: view.highest,
    page: view.page,
  }
}

/** A search, a category or a price bound narrows the view, and Clear filters takes it away. */
export function isFiltered(view: View) {
  return view.search.trim() !== '' || view.category !== null || view.lowest !== null || view.highest !== null
}

/** Narrowed, or another status than Live. With neither, no lots at all means no live auctions. The
 * sort chooses no lots (BUG-99). */
export function isChosen(view: View) {
  return isFiltered(view) || view.show !== firstView.show
}

/** How many of the Filters panel's filters are set: Show, and each price bound. The category
 * chips are not counted, because they stay in view (REQ-28 AC4). */
export function panelFilters(view: View) {
  return [view.showChosen || view.show !== firstView.show, view.lowest !== null, view.highest !== null].filter(Boolean)
    .length
}

export function viewTitle(view: View) {
  return titles[view.show]
}

const searchHints = {
  live: { label: 'Search auctions', hint: 'Search auctions' },
  ending_soon: { label: 'Search auctions', hint: 'Search auctions' },
  scheduled: { label: 'Search scheduled auctions', hint: 'Search scheduled' },
  // Short, so the header's box shows all of it (BUG-5).
  closed: { label: 'Search closed auctions', hint: 'Search closed' },
} satisfies Record<Show, { label: string; hint: string }>

/** The search box's name and the hint it shows, for the view being browsed. */
export function searchHint(view: View) {
  return searchHints[view.show]
}
