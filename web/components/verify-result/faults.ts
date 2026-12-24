// Which entries a failed check found fault with, so the page can name them and the log mark them
// (REQ-10 AC11). The checks in lib/verify/ find them, so the page, the log and tools/verifier/ all
// name the same entries; this only picks those the bid log can mark.

import type { Fault as Found, Verdict } from '@/lib/verify/checks'

export { explain, failedAt } from '@/lib/verify/explain'

/** Why an entry is marked: its maximum, a break in the chain, the result, its time or its bidder. */
export type Why = 'seal' | 'break' | 'result' | 'late' | 'seller'

/** A fault at an entry of the log. */
export interface Fault extends Found {
  seq: number
  why: Why
}

/** The faults at entries, oldest first: what the bid log marks. */
export function entryFaults(verdict: Verdict): Fault[] {
  return verdict.faults.filter((fault): fault is Fault => fault.seq !== null && fault.why !== 'shown')
}
