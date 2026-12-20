import type { DraftIn, DraftOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'

/** The form as the seller sees it. The API decides whether each value is allowed. */
export interface Typed {
  title: string
  description: string
  category: string
  location: string
  price: string
  length: string
  start: 'now' | 'set'
  /** As a date and time field holds it, in this device's time zone: 2026-12-20T19:05. */
  time: string
}

/** Must run in the browser, because the server does not know the seller's time zone. */
export function localTime(time: string) {
  const at = new Date(time)
  return new Date(at.getTime() - at.getTimezoneOffset() * 60_000).toISOString().slice(0, 16)
}

/** Everything but the set time. */
export function typedFrom(draft: DraftOut): Omit<Typed, 'time'> {
  const price = draft.starting_price_cents
  return {
    title: draft.title ?? '',
    description: draft.description ?? '',
    category: draft.category ?? '',
    location: draft.location ?? '',
    price: price === null ? '' : formatPrice(price),
    length: draft.length_days === null ? '' : String(draft.length_days),
    start: draft.starts_at === null ? 'now' : 'set',
  }
}

/**
 * Dollars, such as 2425, $2,425 or 2,425.50, as cents. Null when empty. Anything else is 0, so that
 * the API refuses it.
 */
function cents(price: string) {
  if (!price.trim()) return null
  const parts = /^\$?(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{1,2}))?$/.exec(price.trim())
  if (!parts) return 0
  const [, whole, part = ''] = parts
  return Number(whole.replaceAll(',', '')) * 100 + Number(part.padEnd(2, '0'))
}

export function draftFrom(typed: Typed): DraftIn {
  const start = new Date(typed.time)
  // An empty or impossible time goes as it is, so that the API refuses it.
  const startsAt = Number.isNaN(start.getTime()) ? typed.time : start.toISOString()
  return {
    title: typed.title || null,
    description: typed.description || null,
    category: (typed.category || null) as DraftIn['category'],
    location: typed.location || null,
    starting_price_cents: cents(typed.price),
    length_days: (Number(typed.length) || null) as DraftIn['length_days'],
    starts_at: typed.start === 'now' ? null : startsAt,
  }
}
