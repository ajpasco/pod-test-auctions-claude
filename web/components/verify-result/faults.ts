// Which entries a failed check found fault with, so the page can name them and the log mark them
// (REQ-10 AC11). It reads the same saved log the checks did, in this browser, and asks no server.

import type { Check } from '@/lib/verify/checks'
import { fingerprint } from '@/lib/verify/fingerprints'
import { seal } from '@/lib/verify/seals'
import type { LogEntry, SavedLog } from '@/lib/verify/types'

/** Why an entry is marked: its maximum, a break in the chain, the result, its time or its bidder. */
export type Why = 'seal' | 'break' | 'result' | 'late' | 'seller'

export interface Fault {
  seq: number
  /** The bid's number, for a bid. */
  bid: number | null
  /** As a sentence names it, such as "bid 6" or "the closed entry". */
  name: string
  why: Why
}

const FIRST_PREVIOUS = '0'.repeat(64)
type Data = Record<string, unknown>

/** The entries behind each failed check, oldest first. Never throws. */
export async function findFaults(log: SavedLog, failed: readonly Check[]): Promise<Fault[]> {
  const given = (log as { entries?: unknown } | null)?.entries
  const entries = (Array.isArray(given) ? given : []).filter(
    (entry): entry is LogEntry => typeof entry === 'object' && entry !== null && isData(entry.data),
  )
  const found: Fault[] = []
  const add = (entry: LogEntry, why: Why) => {
    if (found.some((each) => each.seq === entry.seq)) return
    found.push({ seq: entry.seq, bid: bidOf(entry), name: nameOf(entry), why })
  }
  if (failed.includes('seals')) {
    for (const entry of await unsealed(entries)) add(entry, 'seal')
  }
  if (failed.includes('chain')) {
    const explained = found.length > 0
    for (const entry of await broken(entries)) {
      // A changed maximum also changes the reveal that holds it. The bid explains that.
      if (!(explained && entry.kind === 'revealed')) add(entry, 'break')
    }
  }
  if (failed.includes('late')) for (const entry of late(entries)) add(entry, 'late')
  if (failed.includes('seller')) for (const entry of fromSeller(entries)) add(entry, 'seller')
  // A changed entry gives a different result too. Only with nothing else to blame is it the result.
  const closed = entries.at(-1)
  if (failed.includes('rules') && found.length === 0 && closed?.kind === 'closed')
    add(closed, 'result')
  return found.sort((a, b) => a.seq - b.seq)
}

const isData = (value: unknown): value is Data =>
  typeof value === 'object' && value !== null && !Array.isArray(value)

const bidOf = (entry: LogEntry) =>
  entry.kind === 'bid' && typeof entry.data.bid === 'number' ? entry.data.bid : null

function nameOf(entry: LogEntry) {
  const bid = bidOf(entry)
  if (bid !== null) return `bid ${bid}`
  switch (entry.kind) {
    case 'opened':
      return 'the opening entry'
    case 'closed':
      return 'the closed entry'
    case 'revealed':
      return 'the reveal'
    case 'extended':
      return 'the extension'
    case 'cancelled':
      return 'the cancelled entry'
    default:
      return `entry ${entry.seq}`
  }
}

/** Bids whose revealed maximum and salt do not give the seal they published. */
async function unsealed(entries: LogEntry[]) {
  const revealed = new Map<unknown, Data>()
  for (const entry of entries) {
    if (entry.kind !== 'revealed' || !Array.isArray(entry.data.bids)) continue
    for (const each of entry.data.bids) if (isData(each)) revealed.set(each.bid, each)
  }
  const found: LogEntry[] = []
  for (const entry of entries) {
    const shown = bidOf(entry) === null ? undefined : revealed.get(entry.data.bid)
    if (!shown) continue
    const { maximum, salt } = shown
    const matches =
      typeof maximum === 'number' &&
      typeof salt === 'string' &&
      (await seal(maximum, salt).catch(() => null)) === entry.data.seal
    if (!matches) found.push(entry)
  }
  return found
}

/**
 * Entries that do not follow the one before them, or whose own fingerprint does not cover what
 * they say. A removed entry shows at the entry after it, and a changed one at itself.
 */
async function broken(entries: LogEntry[]) {
  const found: LogEntry[] = []
  for (const [place, entry] of entries.entries()) {
    const before = entries[place - 1]
    const follows = before
      ? entry.seq === before.seq + 1 && entry.previous === before.hash
      : entry.seq === 1 && entry.previous === FIRST_PREVIOUS
    const own = await fingerprint({
      seq: entry.seq,
      kind: entry.kind,
      data: entry.data,
      previous: entry.previous,
    }).catch(() => null)
    if (!follows || own !== entry.hash) found.push(entry)
  }
  return found
}

/** Bids at or after the end, as the extensions their bids gave move it. */
function late(entries: LogEntry[]) {
  const opened = entries.find((entry) => entry.kind === 'opened')
  let end = opened?.data.ends
  const found: LogEntry[] = []
  for (const entry of entries) {
    if (entry.kind === 'extended' && typeof entry.data.ends === 'number') end = entry.data.ends
    const time = entry.data.time
    if (
      entry.kind === 'bid' &&
      typeof end === 'number' &&
      typeof time === 'number' &&
      time >= end
    ) {
      found.push(entry)
    }
  }
  return found
}

function fromSeller(entries: LogEntry[]) {
  const seller = entries.find((entry) => entry.kind === 'opened')?.data.seller
  return entries.filter((entry) => entry.kind === 'bid' && entry.data.bidder === seller)
}

/** The sentences after "The log and the recorded result disagree.", one for each kind of fault. */
export function explain(faults: Fault[], log: SavedLog): string {
  const sentences: string[] = []
  const of = (why: Why) => faults.filter((fault) => fault.why === why)
  const many = (why: Why) => of(why).length > 1
  if (of('seal').length) {
    sentences.push(
      `${names(of('seal'))} ${many('seal') ? 'don’t match their seals' : 'doesn’t match its seal'}.`,
    )
  }
  if (of('break').length) sentences.push(`The log breaks at ${names(of('break'))}.`)
  if (of('late').length) sentences.push(`${names(of('late'))} came after the end.`)
  if (of('seller').length) {
    sentences.push(`${names(of('seller'))} ${many('seller') ? 'are' : 'is'} from the seller.`)
  }
  if (of('result').length) sentences.push(resultSentence(log))
  return sentences.map((sentence) => sentence[0]!.toUpperCase() + sentence.slice(1)).join(' ')
}

function resultSentence(log: SavedLog) {
  const entries: unknown = log.entries
  const last: unknown = Array.isArray(entries) ? entries.at(-1) : undefined
  const closed = isData(last) && isData(last.data) ? last.data : undefined
  const recorded =
    (log.winner ?? null) === (closed?.winner ?? null) &&
    (log.price ?? null) === (closed?.price ?? null)
  return recorded
    ? 'The closed entry’s winner and price aren’t what the rules give.'
    : 'The recorded winner and price don’t match the closed entry.'
}

/** "Check failed at bid 6." over the bid log. */
export function failedAt(faults: Fault[]) {
  return faults.length ? `Check failed at ${names(faults)}.` : 'Check failed.'
}

/** "bid 6", "bids 6 and 8", or "bid 3 and the closed entry". */
function names(faults: Fault[]) {
  const bids = faults.flatMap((fault) => (fault.bid === null ? [] : [String(fault.bid)]))
  const others = faults.filter((fault) => fault.bid === null).map((fault) => fault.name)
  const parts: string[] = []
  if (bids.length === 1) parts.push(`bid ${bids[0]}`)
  if (bids.length > 1) parts.push(`bids ${list(bids)}`)
  return list([...parts, ...others])
}

const list = (items: string[]) => new Intl.ListFormat('en', { type: 'conjunction' }).format(items)
