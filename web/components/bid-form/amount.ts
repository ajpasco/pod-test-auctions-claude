import { increment } from '@/lib/verify/increments'

/**
 * The cents in what was typed: dollars with up to two decimals, with or without a $ sign and
 * commas. Null when it is not such an amount.
 */
export function toCents(typed: string): number | null {
  const found = /^\$?\s*(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?$/.exec(typed.trim())
  if (!found) return null
  const cents = Number(found[1].replaceAll(',', '')) * 100 + Number((found[2] ?? '').padEnd(2, '0'))
  return Number.isSafeInteger(cents) ? cents : null
}

/** What plus adds: one increment, for the amount it starts from (REQ-3 AC8). */
export const stepUp = (cents: number) => increment(cents)

/** What minus takes away: the increment of the amount just below, so minus undoes plus. */
export const stepDown = (cents: number) => Math.min(cents, increment(cents - 1))
