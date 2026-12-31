// Each bid's revealed maximum and whether it matches the seal the bid published, as a Sold result
// lists them (REQ-10 AC9; docs/mockup.html#v-result). The bid log pairs them the same way: a bid's
// own revealed maximum, found by its bid number, against its own entry's seal.

import { seal } from './seals.ts'
import type { SavedLog } from './types.ts'

export interface RevealedMaximum {
  bid: number
  bidder: number
  /** In cents. Null when the reveal holds no one maximum for this bid. */
  maximum: number | null
  matches: boolean
}

type Data = Record<string, unknown>
const isData = (value: unknown): value is Data => typeof value === 'object' && value !== null && !Array.isArray(value)

/** Every bid of the log, newest first. Never throws: a maximum it cannot read does not match. */
export async function revealedMaximums(log: SavedLog): Promise<RevealedMaximum[]> {
  const entries: unknown[] = isData(log) && Array.isArray(log.entries) ? log.entries : []
  const reveals = entries
    .filter((entry): entry is Data => isData(entry) && entry.kind === 'revealed' && isData(entry.data))
    .flatMap((entry) => {
      const bids = (entry.data as Data).bids
      return Array.isArray(bids) ? bids.filter(isData) : []
    })
  const rows: RevealedMaximum[] = []
  for (const entry of entries) {
    if (!isData(entry) || entry.kind !== 'bid' || !isData(entry.data)) continue
    const { bid, bidder } = entry.data
    if (typeof bid !== 'number' || typeof bidder !== 'number') continue
    const own = reveals.filter((each) => each.bid === bid)
    const mine = own.length === 1 ? own[0]! : undefined
    const maximum = mine && Number.isSafeInteger(mine.maximum) ? (mine.maximum as number) : null
    const matches =
      maximum !== null &&
      typeof mine!.salt === 'string' &&
      (await seal(maximum, mine!.salt)) === entry.data.seal
    rows.push({ bid, bidder, maximum, matches })
  }
  return rows.reverse()
}
