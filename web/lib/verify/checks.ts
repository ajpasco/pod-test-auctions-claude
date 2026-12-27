// The same checks as api/app/log/checks.py. The shared logs in tests/vectors/auctions/ keep the two
// giving the same answers. They read only the saved log they are given and ask no server. The page,
// its failed-check marking and tools/verifier/ all read their answers here, entry by entry.

import { body, FIRST_PREVIOUS, fingerprint, receiptCode } from './fingerprints.ts'
import { increment } from './increments.ts'
import { lowestNext, type Maximum, standing } from './price.ts'
import { seal } from './seals.ts'
import type { LogEntry, SavedLog } from './types.ts'

/** In the order the page shows them. */
export const CHECKS = ['chain', 'seals', 'rules', 'late', 'seller'] as const
export type Check = (typeof CHECKS)[number]

/** Why an entry is named: its maximum, a break in the chain, the result, its time, its bidder, or
 * a field of the file that differs from the lot shown. */
export type Why = 'seal' | 'break' | 'result' | 'late' | 'seller' | 'shown'

/** Something a failed check found fault with. */
export interface Fault {
  check: Check
  /** The entry's number in the log. Null for a field of the file itself. */
  seq: number | null
  /** The bid's number, for a bid. */
  bid: number | null
  /** As a sentence names it, such as "bid 6", "the closed entry" or "the lot number". */
  name: string
  why: Why
}

/** What the page shows for the lot, to compare with the file (BUG-181). Amounts are in cents. */
export interface Shown {
  lot: number
  status: string
  winner: number | null
  price: number | null
}

/** The checks that ran and failed, what they found, and the result the log gives. In cents. */
export interface Verdict {
  /** All five for a closed log, or a file with no status; only the chain while the maximums are
   * still sealed. */
  ran: Check[]
  failed: Check[]
  passed: boolean
  /** Oldest entry first, after the file's own fields. */
  faults: Fault[]
  /** The maximums are still sealed, so there is no result to check. */
  sealed: boolean
  bids: number
  winner: number | null
  price: number | null
  winningMaximum: number | null
  runnerUpMaximum: number | null
  increment: number | null
  finalFingerprint: string | null
}

// A bid in the last two minutes moves the end to two minutes after it (REQ-4 AC1).
const EXTENSION_MS = 2 * 60 * 1000
// While these, the maximums stay sealed, so only the chain can be checked.
const SEALED = ['scheduled', 'live', 'cancelled']
const KINDS = ['opened', 'bid', 'extended', 'revealed', 'closed', 'cancelled']

type Data = Record<string, unknown>
type Entry = { lot: unknown; seq: unknown; kind: unknown; data: Data; previous: unknown; hash: unknown; code?: unknown }
type Bid = { entry: Entry; data: Data; maximum: number; salt: unknown }

/** The log is not one the app could have written, so the check that met it fails. */
class Spoiled extends Error {}

/** One check as it runs: the entries it found fault with, and the one it was reading. */
class Run {
  found: Entry[] = []
  /** Entries whose one fault is their own fingerprint: what a changed value inside them gives. */
  changed: Entry[] = []
  at: Entry | null = null
  fault(entry: Entry) {
    if (!this.found.includes(entry)) this.found.push(entry)
  }
}

interface Ran {
  failed: boolean
  found: Entry[]
  changed: Entry[]
  stopped: Entry | null
}

/** Whether a check ran and passed. One the file's status kept from running never passes. */
export function passes(verdict: Verdict, check: Check) {
  return verdict.ran.includes(check) && !verdict.failed.includes(check)
}

/** Runs every check on a saved log. Never throws: whatever it cannot read fails. */
export async function verify(log: SavedLog, shown?: Shown): Promise<Verdict> {
  const file = (isData(log) ? log : {}) as Data
  const entries = (Array.isArray(file.entries) ? file.entries : []) as Entry[]
  const status = file.status
  // The page shows a closed lot, so every check runs whatever the file's status says (BUG-181).
  const decides = shown ? shown.status : status
  const sealed = typeof decides === 'string' && SEALED.includes(decides)
  const ran: Check[] = sealed ? ['chain'] : [...CHECKS]
  const tests: Record<Check, (run: Run) => unknown> = {
    chain: (run) => chain(run, file, entries, status),
    seals: (run) => seals(run, entries),
    rules: (run) => rules(run, file, entries),
    late: (run) => late(run, entries),
    seller: (run) => seller(run, entries),
  }
  const results = new Map<Check, Ran>()
  for (const check of ran) results.set(check, await attempt(tests[check]))
  const differences = shown ? differ(file, shown) : []
  // A sold lot had bids, so a file with none has no maximums to check against their seals (BUG-227).
  if (shown && shown.winner !== null && results.has('seals') && count(entries, 'bid') === 0) {
    results.set('seals', { ...results.get('seals')!, failed: true })
  }
  for (const { check } of differences) {
    // A check the file's status kept from running still fails on the lot shown.
    const ran = results.get(check) ?? { failed: true, found: [], changed: [], stopped: null }
    results.set(check, { ...ran, failed: true })
  }
  const failed = CHECKS.filter((check) => results.get(check)?.failed)
  const faults = [...differences, ...merge(results)]
  const verdict = { ran, failed, passed: failed.length === 0, faults, sealed }
  if (sealed) {
    const last = entries.at(-1)
    const hash = isData(last) && typeof last.hash === 'string' ? last.hash : null
    return { ...verdict, ...nothingFound, bids: count(entries, 'bid'), finalFingerprint: hash }
  }
  try {
    return { ...verdict, ...outcome(entries) }
  } catch {
    return { ...verdict, ...nothingFound }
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

async function attempt(test: (run: Run) => unknown): Promise<Ran> {
  const run = new Run()
  try {
    await test(run)
  } catch {
    // Python's copy fails the check on whatever it cannot read, and so does this one.
    return { failed: true, found: run.found, changed: run.changed, stopped: run.at }
  }
  return { failed: run.found.length > 0, found: run.found, changed: run.changed, stopped: null }
}

/**
 * The entries to name, each once, oldest first. A changed maximum also changes the reveal that holds
 * it, so the bid explains that. A changed entry gives a different result too, so the result is named
 * only with nothing else to blame, and where a check stopped only with nothing found at all.
 */
function merge(results: Map<Check, Ran>): Fault[] {
  const named = new Map<Entry, Why>()
  const add = (entries: Entry[] | undefined, why: Why, skip?: (entry: Entry) => boolean) => {
    for (const entry of entries ?? []) if (!named.has(entry) && !skip?.(entry)) named.set(entry, why)
  }
  const seals = results.get('seals')?.found ?? []
  const chain = results.get('chain')
  add(seals, 'seal')
  // A changed maximum changes only the reveal's own fingerprint. Any other break there is named.
  const explained = (entry: Entry) =>
    seals.length > 0 && isData(entry) && entry.kind === 'revealed' && !!chain?.changed.includes(entry)
  add(chain?.found, 'break', explained)
  add(results.get('late')?.found, 'late')
  add(results.get('seller')?.found, 'seller')
  if (named.size === 0) add(results.get('rules')?.found, 'result')
  // Then where a check stopped, the result's last: a log that cannot be read gives no result either.
  const why: Record<Check, Why> = { chain: 'break', seals: 'seal', rules: 'result', late: 'late', seller: 'seller' }
  for (const last of [false, true]) {
    if (named.size > 0) break
    for (const [check, { failed, stopped }] of results) {
      if (!failed || !stopped || (check === 'rules') !== last) continue
      // Only a bid's maximum shows a seal's fault, so another entry is named as a break.
      add([stopped], why[check] === 'seal' && bidOf(stopped) === null ? 'break' : why[check])
    }
  }
  const check: Record<Why, Check> = {
    seal: 'seals',
    break: 'chain',
    result: 'rules',
    late: 'late',
    seller: 'seller',
    shown: 'chain',
  }
  return [...named]
    .map(([entry, why]) => ({ check: check[why], seq: seqOf(entry), bid: bidOf(entry), name: nameOf(entry), why }))
    .filter((fault): fault is Fault & { seq: number } => fault.seq !== null)
    .sort((a, b) => a.seq - b.seq)
}

/** The file's own fields that differ from the lot the page shows. */
function differ(file: Data, shown: Shown): Fault[] {
  const found: Fault[] = []
  const add = (check: Check, name: string) => found.push({ check, seq: null, bid: null, name, why: 'shown' })
  if (file.lot !== shown.lot) add('chain', 'the lot number')
  if (file.status !== shown.status) add('chain', 'the status')
  if ((file.winner ?? null) !== shown.winner) add('rules', 'the winner')
  if ((file.price ?? null) !== shown.price) add('rules', 'the price')
  return found
}

function isData(value: unknown): value is Data {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function whole(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value)) throw new Spoiled()
  return value
}

function data(entry: Entry): Data {
  const found = isData(entry) ? entry.data : undefined
  if (!isData(found)) throw new Spoiled()
  return found
}

function kind(entry: Entry): unknown {
  if (!isData(entry) || !('kind' in entry)) throw new Spoiled()
  return entry.kind
}

const of = (entries: Entry[], wanted: string) => entries.filter((entry) => kind(entry) === wanted)
const count = (entries: Entry[], wanted: string) =>
  entries.filter((entry) => isData(entry) && entry.kind === wanted).length

function opened(entries: Entry[]) {
  if (entries.length === 0 || kind(entries[0]!) !== 'opened') throw new Spoiled()
  return data(entries[0]!)
}

function closed(entries: Entry[]) {
  const last = entries.at(-1)
  if (!last || kind(last) !== 'closed') throw new Spoiled()
  return data(last)
}

const seqOf = (entry: Entry) => (isData(entry) && typeof entry.seq === 'number' ? entry.seq : null)

function bidOf(entry: Entry) {
  if (!isData(entry) || entry.kind !== 'bid' || !isData(entry.data)) return null
  return typeof entry.data.bid === 'number' ? entry.data.bid : null
}

function nameOf(entry: Entry) {
  const bid = bidOf(entry)
  if (bid !== null) return `bid ${bid}`
  switch (isData(entry) ? entry.kind : undefined) {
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
      return `entry ${seqOf(entry) ?? '?'}`
  }
}

/**
 * Entries are unbroken and in order: each is numbered after the one before, carries its fingerprint
 * and has its own, names the file's lot, and a bid carries its receipt code. It opens at the file's
 * starting price, each bid is numbered after the last, and the entries' kinds fit the status: a
 * closed log has the reveal just before the close, and the close last; a cancelled one ends with its
 * cancelled entry; a scheduled one has no entries yet.
 */
async function chain(run: Run, file: Data, entries: Entry[], status: unknown) {
  for (const [place, entry] of entries.entries()) {
    run.at = entry
    if (!isData(entry) || !isData(entry.data)) {
      run.fault(entry)
      continue
    }
    const before = entries[place - 1]
    const follows = before
      ? isData(before) && entry.seq === (before.seq as number) + 1 && entry.previous === before.hash
      : entry.seq === 1 && entry.previous === FIRST_PREVIOUS
    const own = await fingerprint(
      entry.previous as string,
      // Any other kind or value gives a fingerprint the entry cannot match, or a TypeError.
      body(entry as unknown as LogEntry),
    ).catch(() => null)
    const bid = bidOf(entry)
    const code = entry.kind !== 'bid' || (bid !== null && entry.code === receiptCode(bid, String(entry.hash)))
    const others = follows && entry.lot === file.lot && code
    if (others && own !== entry.hash) run.changed.push(entry)
    if (!others || own !== entry.hash) run.fault(entry)
  }
  run.at = null
  const kinds = entries.map((entry) => (isData(entry) ? entry.kind : undefined))
  const last = entries.length - 1
  const isClosed = typeof status !== 'string' || !SEALED.includes(status)
  if (status === 'scheduled') {
    for (const entry of entries) run.fault(entry)
  } else if (entries.length === 0) {
    throw new Spoiled()
  } else if (kinds[0] !== 'opened' && !(status === 'cancelled' && last === 0)) {
    run.fault(entries[0]!)
  }
  for (const [place, entry] of entries.entries()) {
    const what = kinds[place]
    const fits =
      typeof what === 'string' &&
      KINDS.includes(what) &&
      (what !== 'opened' || place === 0) &&
      (what !== 'closed' || (isClosed && place === last)) &&
      (what !== 'cancelled' || (status === 'cancelled' && place === last)) &&
      (what !== 'revealed' || (isClosed && place === last - 1 && kinds[last] === 'closed'))
    if (!fits) run.fault(entry)
  }
  if (isClosed && kinds[last] !== 'closed') run.fault(entries[last]!)
  if (status === 'cancelled' && kinds[last] !== 'cancelled') run.fault(entries[last]!)
  let number = 0
  for (const [place, entry] of entries.entries()) {
    if (kinds[place] !== 'bid') continue
    number += 1
    if (bidOf(entry) !== number) {
      run.fault(entry)
      break
    }
  }
  whole(file.lot)
  const start = whole(file.start)
  if (kinds[0] === 'opened') {
    run.at = entries[0]!
    if (data(entries[0]!).start !== start) run.fault(entries[0]!)
  }
}

/**
 * Each bid entry by its number, with its revealed maximum and salt. Throws unless the reveal gives
 * exactly the logged bids, in bid order.
 */
function revealed(entries: Entry[]): Map<number, Bid> {
  const bids = new Map(of(entries, 'bid').map((entry) => [whole(data(entry).bid), entry]))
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
    numbers.map((number, place) => {
      const entry = bids.get(number)!
      return [number, { entry, data: data(entry), maximum: whole(shown[place]!.maximum), salt: shown[place]!.salt }]
    }),
  )
}

function list(value: unknown): unknown[] {
  if (!Array.isArray(value)) throw new Spoiled()
  return value
}

/** Maximums match their seals. */
async function seals(run: Run, entries: Entry[]) {
  run.at = entries.find((entry) => isData(entry) && entry.kind === 'revealed') ?? null
  for (const bid of revealed(entries).values()) {
    run.at = bid.entry
    const matches = typeof bid.salt === 'string' && (await seal(bid.maximum, bid.salt)) === bid.data.seal
    if (!matches) run.fault(bid.entry)
  }
}

function maximums(entries: Entry[]): Maximum[] {
  return [...revealed(entries).entries()]
    .sort(([a], [b]) => a - b)
    .map(([, bid]) => ({ bidder: whole(bid.data.bidder), maximumCents: bid.maximum }))
}

/** The rules give the same winner and price as the closed entry and the file's own record. */
function rules(run: Run, file: Data, entries: Entry[]) {
  const start = whole(opened(entries).start)
  const last = entries.at(-1)!
  run.at = last
  const { winner, price } = closed(entries)
  const bids = maximums(entries)
  let given: [number | null, number | null] = [null, null]
  if (bids.length > 0) {
    const found = standing(bids, start)
    given = [found.leader, found.priceCents]
  }
  if (winner !== given[0] || price !== given[1]) run.fault(last)
  if ((file.winner ?? null) !== given[0] || (file.price ?? null) !== given[1]) run.fault(last)
}

/**
 * No bids after the end, or before the opening, and bid times never go back. A bid in the last two
 * minutes is followed by the extension it gives, and the end moves only by such an extension (REQ-4
 * AC1). Each bid is at least the lowest maximum allowed when it came (BUG-186, BUG-193).
 */
async function late(run: Run, entries: Entry[]) {
  const first = opened(entries)
  let end = whole(first.ends)
  const starts = whole(first.starts)
  let lastBid: Data | null = null
  let owed: Entry | null = null
  for (const entry of entries) {
    run.at = entry
    const found = data(entry)
    const what = kind(entry)
    if (what === 'extended') {
      const moved = whole(found.ends)
      const follows =
        lastBid !== null && found.bid === lastBid.bid && moved === (lastBid.time as number) + EXTENSION_MS && moved > end
      if (follows) [end, owed] = [moved, null]
      else run.fault(entry)
    } else if (owed) {
      run.fault(owed)
      owed = null
    }
    lastBid = null
    if (what === 'bid') {
      const time = whole(found.time)
      if (time >= end || time < starts) run.fault(entry)
      lastBid = found
      owed = end < time + EXTENSION_MS ? entry : null
    }
  }
  if (owed) run.fault(owed)
  const bids = of(entries, 'bid').toSorted((a, b) => whole(data(a).bid) - whole(data(b).bid))
  for (const [place, entry] of bids.entries()) {
    run.at = entry
    if (place > 0 && whole(data(entry).time) < whole(data(bids[place - 1]!).time)) run.fault(entry)
  }
  await minimums(run, entries, whole(first.start))
}

/** Each revealed maximum is at least the lowest one its bidder could enter at that moment. A reveal
 * that cannot be read, or that does not match its seals, is the seals check's to fail. */
async function minimums(run: Run, entries: Entry[], start: number) {
  let bids: Bid[]
  try {
    bids = [...revealed(entries).entries()].sort(([a], [b]) => a - b).map(([, bid]) => bid)
    const sealing = new Run()
    await seals(sealing, entries)
    if (sealing.found.length > 0) return
  } catch {
    return
  }
  const before: Maximum[] = []
  for (const bid of bids) {
    run.at = bid.entry
    const bidder = whole(bid.data.bidder)
    if (bid.maximum < lowestNext(before, start, bidder)) {
      run.fault(bid.entry)
      return
    }
    before.push({ bidder, maximumCents: bid.maximum })
  }
}

/** No bids from the seller. */
function seller(run: Run, entries: Entry[]) {
  const theSeller = whole(opened(entries).seller)
  for (const entry of of(entries, 'bid')) {
    run.at = entry
    if (data(entry).bidder === theSeller) run.fault(entry)
  }
}

/** The result to show: the recorded winner and price, and the maximums behind them. */
function outcome(entries: Entry[]) {
  const recorded = closed(entries)
  if (!('winner' in recorded) || !('price' in recorded)) throw new Spoiled()
  const { winner, price } = recorded
  const found = {
    ...nothingFound,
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

/** What a receipt's check found in the saved log (REQ-10 AC6, AC8). */
export interface ReceiptVerdict {
  /** The receipt's entry in the log, or null when the file has no bid of its number. */
  seq: number | null
  /** The bid's number, as the code gives it. */
  bid: number | null
  bidder: number | null
  /** Every entry from the first to this one recomputes and follows the one before, and the code is
   * this entry's. */
  fingerprint: boolean
  /** The revealed maximum matches the bid's seal. Null while the maximums are still sealed. */
  seal: boolean | null
  /** Once sold: the closed entry's winner and price, and whether this bid's bidder won. Null while
   * no one has won. */
  outcome: { won: boolean; winner: number; price: number } | null
}

/** Checks a receipt code against a saved log, as a visitor's browser does. `shown` is the lot and
 * status the receipt is for, which the file must agree with. Never throws. */
export async function checkReceipt(log: SavedLog, typed: string, shown?: { lot: number; status: string }) {
  const code = typed.trim().toLowerCase()
  const number = /^(\d+)-[0-9a-f]{12}$/.exec(code)
  const found: ReceiptVerdict = { seq: null, bid: number ? Number(number[1]) : null, bidder: null, fingerprint: false, seal: false, outcome: null }
  const file = (isData(log) ? log : {}) as Data
  const entries = (Array.isArray(file.entries) ? file.entries : []) as Entry[]
  // The entry the code was made from: a dishonest file could hold another entry of this number.
  const place = entries.findIndex(
    (entry) => found.bid !== null && bidOf(entry) === found.bid && receiptCode(found.bid, String(entry.hash)) === code,
  )
  if (place < 0) return found
  const entry = entries[place]!
  const status = shown ? shown.status : file.status
  found.seq = seqOf(entry)
  found.bidder = typeof entry.data.bidder === 'number' ? entry.data.bidder : null
  found.fingerprint =
    (await unbroken(entries.slice(0, place + 1), file.lot)) &&
    (!shown || (file.lot === shown.lot && file.status === shown.status))
  if (typeof status === 'string' && SEALED.includes(status)) {
    found.seal = null
    return found
  }
  try {
    // Its own revealed maximum, found by its bid number, against its own entry's seal: the same
    // pairing its row in the log shows, whatever else the reveal holds (BUG-250).
    const reveals = of(entries, 'revealed').flatMap((each) => list(data(each).bids))
    const own = reveals.filter((each) => isData(each) && each.bid === found.bid) as Data[]
    const mine = own.length === 1 ? own[0]! : undefined
    found.seal =
      !!mine && typeof mine.salt === 'string' && (await seal(whole(mine.maximum), mine.salt)) === entry.data.seal
  } catch {
    found.seal = false
  }
  if (status === 'sold') {
    // Only a file that passes every check, whose closed entry gives the winner and price it
    // records, says who won. An entry changed after the receipt's would otherwise speak (BUG-250).
    const last = entries.at(-1)
    const closing = isData(last) && last.kind === 'closed' && isData(last.data) ? last.data : {}
    const { winner, price } = closing
    const agrees = winner === file.winner && price === file.price
    if (typeof winner === 'number' && typeof price === 'number' && agrees && (await verify(log)).passed) {
      found.outcome = { won: found.bidder === winner, winner, price }
    }
  }
  return found
}

/** Each entry is numbered after the one before, follows its fingerprint, names the file's lot and
 * recomputes to its own. */
async function unbroken(entries: Entry[], lot: unknown) {
  let previous = FIRST_PREVIOUS
  for (const [place, entry] of entries.entries()) {
    if (!isData(entry) || !isData(entry.data)) return false
    if (entry.seq !== place + 1 || entry.previous !== previous || entry.lot !== lot) return false
    const own = await fingerprint(previous, body(entry as unknown as LogEntry)).catch(() => null)
    if (own === null || own !== entry.hash) return false
    previous = own
  }
  return true
}
