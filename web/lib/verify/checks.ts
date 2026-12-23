// The same checks as api/app/log/checks.py. The shared logs in tests/vectors/auctions/ keep the two
// giving the same answers. They read only the saved log they are given and ask no server.

import { fingerprint } from './fingerprints.ts'
import { increment } from './increments.ts'
import { type Maximum, standing } from './price.ts'
import { seal } from './seals.ts'
import type { LogEntry, SavedLog } from './types.ts'

/** In the order the page shows them. */
export const CHECKS = ['chain', 'seals', 'rules', 'late', 'seller'] as const
export type Check = (typeof CHECKS)[number]

/** The checks that failed, and the result the log gives. Amounts are in cents. */
export interface Verdict {
  failed: Check[]
  passed: boolean
  bids: number
  winner: number | null
  price: number | null
  winningMaximum: number | null
  runnerUpMaximum: number | null
  increment: number | null
  finalFingerprint: string | null
}

const FIRST_PREVIOUS = '0'.repeat(64)
// A bid in the last two minutes moves the end to two minutes after it (REQ-4 AC1).
const EXTENSION_MS = 2 * 60 * 1000

type Data = Record<string, unknown>
type Entry = { seq: unknown; kind: unknown; data: Data; previous: unknown; hash: unknown }
type Bid = Data & { maximum: number; salt: unknown }

/** The log is not one the app could have written, so the check that met it fails. */
class Spoiled extends Error {}

/** Runs every check on a saved log. Never throws: whatever it cannot read fails. */
export async function verify(log: SavedLog): Promise<Verdict> {
  const given = (log as unknown as Data | null)?.entries
  const entries = (Array.isArray(given) ? given : []) as Entry[]
  const recorded = (typeof log === 'object' && log !== null ? log : {}) as Data
  const results: Record<Check, boolean> = {
    chain: await passes(() => chain(entries)),
    seals: await passes(() => seals(entries)),
    rules: await passes(() => rules(recorded, entries)),
    late: await passes(() => late(entries)),
    seller: await passes(() => seller(entries)),
  }
  const failed = CHECKS.filter((name) => !results[name])
  try {
    return outcome(failed, entries)
  } catch {
    return { ...nothingFound, failed, passed: failed.length === 0 }
  }
}

const nothingFound = {
  bids: 0,
  winner: null,
  price: null,
  winningMaximum: null,
  runnerUpMaximum: null,
  increment: null,
  finalFingerprint: null,
}

async function passes(test: () => unknown) {
  try {
    await test()
    return true
  } catch {
    // Python's copy fails the check on whatever it cannot read, and so does this one.
    return false
  }
}

function whole(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value)) throw new Spoiled()
  return value
}

function data(entry: Entry): Data {
  const found = entry.data
  if (typeof found !== 'object' || found === null || Array.isArray(found)) throw new Spoiled()
  return found
}

function kind(entry: Entry): unknown {
  if (typeof entry !== 'object' || entry === null || !('kind' in entry)) throw new Spoiled()
  return entry.kind
}

const of = (entries: Entry[], wanted: string) => entries.filter((entry) => kind(entry) === wanted)

function opened(entries: Entry[]) {
  if (entries.length === 0 || kind(entries[0]!) !== 'opened') throw new Spoiled()
  return data(entries[0]!)
}

function closed(entries: Entry[]) {
  const last = entries.at(-1)
  if (!last || kind(last) !== 'closed') throw new Spoiled()
  return data(last)
}

/**
 * Entries are unbroken and in order: each is numbered after the one before, carries its
 * fingerprint and has its own. It opens, each bid is numbered after the last, the reveal comes just
 * before the close, and the close is last.
 */
async function chain(entries: Entry[]) {
  let previous = FIRST_PREVIOUS
  for (const [place, entry] of entries.entries()) {
    const seq = place + 1
    if (entry.seq !== seq || entry.previous !== previous) throw new Spoiled()
    const found = await fingerprint({
      seq,
      // Any other kind or value gives a fingerprint the entry cannot match, or a TypeError.
      kind: kind(entry) as LogEntry['kind'],
      data: data(entry) as LogEntry['data'],
      previous,
    })
    if (entry.hash !== found) throw new Spoiled()
    previous = found
  }
  opened(entries)
  closed(entries)
  const kinds = entries.map(kind)
  const count = (wanted: string) => kinds.filter((each) => each === wanted).length
  if (count('opened') !== 1 || count('closed') !== 1) throw new Spoiled()
  if (kinds.includes('cancelled') || count('revealed') > 1) throw new Spoiled()
  if (kinds.includes('revealed') && kinds.indexOf('revealed') !== kinds.length - 2) throw new Spoiled()
  const numbers = of(entries, 'bid').map((entry) => data(entry).bid)
  if (numbers.some((number, place) => number !== place + 1)) throw new Spoiled()
}

/**
 * Each bid entry by its number, with its revealed maximum and salt. Throws unless the reveal gives
 * exactly the logged bids, in bid order.
 */
function revealed(entries: Entry[]): Map<number, Bid> {
  const bids = new Map(of(entries, 'bid').map((entry) => [whole(data(entry).bid), data(entry)]))
  const reveals = of(entries, 'revealed')
  if (bids.size === 0) {
    if (reveals.some((each) => list(data(each).bids).length > 0)) throw new Spoiled()
    return new Map()
  }
  if (reveals.length !== 1) throw new Spoiled()
  const shown = list(data(reveals[0]!).bids) as Data[]
  const numbers = [...bids.keys()].sort((a, b) => a - b)
  if (shown.length !== numbers.length) throw new Spoiled()
  if (shown.some((each, place) => whole(each.bid) !== numbers[place])) throw new Spoiled()
  return new Map(
    numbers.map((number, place) => [
      number,
      { ...bids.get(number)!, maximum: whole(shown[place]!.maximum), salt: shown[place]!.salt },
    ]),
  )
}

function list(value: unknown): unknown[] {
  if (!Array.isArray(value)) throw new Spoiled()
  return value
}

/** Maximums match their seals. */
async function seals(entries: Entry[]) {
  for (const bid of revealed(entries).values()) {
    if (typeof bid.salt !== 'string') throw new Spoiled()
    if ((await seal(bid.maximum, bid.salt)) !== bid.seal) throw new Spoiled()
  }
}

function maximums(entries: Entry[]): Maximum[] {
  return [...revealed(entries).entries()]
    .sort(([a], [b]) => a - b)
    .map(([, bid]) => ({ bidder: whole(bid.bidder), maximumCents: bid.maximum }))
}

/** The rules give the same winner and price as the closed entry and the file's own record. */
function rules(log: Data, entries: Entry[]) {
  const start = whole(opened(entries).start)
  const { winner, price } = closed(entries)
  const bids = maximums(entries)
  let given: [number | null, number | null] = [null, null]
  if (bids.length > 0) {
    const found = standing(bids, start)
    given = [found.leader, found.priceCents]
  }
  if (winner !== given[0] || price !== given[1]) throw new Spoiled()
  if ((log.winner ?? null) !== given[0] || (log.price ?? null) !== given[1]) throw new Spoiled()
}

/** No bids after the end. The end moves only by an extension that its bid gives. */
function late(entries: Entry[]) {
  let end = whole(opened(entries).ends)
  let lastBid: Data | null = null
  for (const entry of entries) {
    const found = data(entry)
    const what = kind(entry)
    if (what === 'bid') {
      if (whole(found.time) >= end) throw new Spoiled()
      lastBid = found
      continue
    }
    if (what === 'extended') {
      const moved = whole(found.ends)
      if (lastBid === null || found.bid !== lastBid.bid) throw new Spoiled()
      if (moved !== (lastBid.time as number) + EXTENSION_MS || moved <= end) throw new Spoiled()
      end = moved
    }
    lastBid = null
  }
}

/** No bids from the seller. */
function seller(entries: Entry[]) {
  const theSeller = whole(opened(entries).seller)
  if (of(entries, 'bid').some((entry) => data(entry).bidder === theSeller)) throw new Spoiled()
}

/** The result to show: the recorded winner and price, and the maximums behind them. */
function outcome(failed: Check[], entries: Entry[]): Verdict {
  const recorded = closed(entries)
  if (!('winner' in recorded) || !('price' in recorded)) throw new Spoiled()
  const { winner, price } = recorded
  const found: Verdict = {
    ...nothingFound,
    failed,
    passed: failed.length === 0,
    bids: of(entries, 'bid').length,
    winner: winner as number | null,
    price: price as number | null,
    finalFingerprint: entries.at(-1)!.hash as string,
  }
  if (winner === null) return found
  const best = new Map<number, number>()
  try {
    for (const { bidder, maximumCents } of maximums(entries)) {
      best.set(bidder, Math.max(best.get(bidder) ?? 0, maximumCents))
    }
  } catch {
    return found
  }
  const winning = best.get(winner as number) ?? null
  best.delete(winner as number)
  const runnerUp = best.size > 0 ? Math.max(...best.values()) : null
  return {
    ...found,
    winningMaximum: winning,
    runnerUpMaximum: runnerUp,
    increment: runnerUp === null ? null : increment(runnerUp),
  }
}
