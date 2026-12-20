import type { ReadLotsData } from '@/lib/api/generated/types.gen'

/** What the API takes to choose the lots. */
export type LotsQuery = NonNullable<ReadLotsData['query']>
type Show = NonNullable<LotsQuery['show']>
type Sort = NonNullable<LotsQuery['sort']>
export type Category = NonNullable<LotsQuery['category']>

/** What is being browsed, as the page's address keeps it. Prices are in cents. */
export interface View {
  /** The words searched for, as typed. Empty for no search. */
  search: string
  show: Show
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

/** In the order of the category row, which never changes. */
export const categories = [
  'Cars',
  'Watches',
  'Cameras',
  'Furniture',
  'Audio',
  'Instruments',
  'Lighting',
  'Bicycles',
  'Art',
  'Other',
] as const satisfies readonly Category[]

const titles = {
  live: 'Live auctions',
  ending_soon: 'Ending soon',
  scheduled: 'Scheduled auctions',
  closed: 'Closed auctions',
} satisfies Record<Show, string>

export const firstView: View = {
  search: '',
  show: 'live',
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

/** The view an address asks for. What it cannot read is left as it first is. */
export function readView(params: Params): View {
  const price = (name: string) => {
    const read = cents(first(params[name]) ?? '')
    return typeof read === 'number' ? read : null
  }
  return {
    search: (first(params.q) ?? '').trim(),
    show: oneOf(first(params.show), Object.keys(shows) as Show[]) ?? firstView.show,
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
  if (view.show !== firstView.show) params.set('show', view.show)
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

/** Anything but the first view, where no lots at all means no live auctions. */
export function isChosen(view: View) {
  return viewHref({ ...view, page: 1 }) !== '/'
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
