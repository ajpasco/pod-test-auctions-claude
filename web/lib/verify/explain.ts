// How the page and tools/verifier/ word what the checks found, so both say the same.

import { CHECKS, type Check, type Fault, passes, type Verdict, type Why } from './checks.ts'
import type { SavedLog } from './types.ts'

/** Each check's line, as the page lists it. */
export function label(check: Check, bids: number) {
  switch (check) {
    case 'chain':
      return 'Entries are unbroken and in order'
    case 'seals':
      if (bids === 1) return 'The maximum matches its seal'
      return bids > 1 ? `All ${bids} maximums match their seals` : 'Maximums match their seals'
    case 'rules':
      return 'The rules give the same winner and price'
    case 'late':
      return 'No bids after the end'
    case 'seller':
      return 'No bids from the seller'
  }
}

/** The checks a log with no bids can fail (REQ-10 AC9). */
const UNSOLD: readonly Check[] = ['chain', 'rules']

/** The checks a result lists, in order: all five, or for an Unsold lot the two a log with no bids
 * can fail and any other that fails (REQ-10 AC9). The page and tools/verifier/ both list these. */
export function listed(verdict: Verdict, unsold: boolean): Check[] {
  return unsold ? CHECKS.filter((check) => UNSOLD.includes(check) || !passes(verdict, check)) : [...CHECKS]
}

/** A listed check's line: an Unsold result's rules give no winner. */
export function listedLabel(check: Check, verdict: Verdict, unsold: boolean) {
  return unsold && check === 'rules' ? 'The rules give no winner' : label(check, verdict.bids)
}

/** The sentences after "The log and the recorded result disagree.", one for each kind of fault. */
export function explain(faults: readonly Fault[], log: SavedLog): string {
  const sentences: string[] = []
  const of = (why: Why) => faults.filter((fault) => fault.why === why)
  const many = (why: Why) => of(why).length > 1
  if (of('shown').length) {
    sentences.push(`The file’s ${list(of('shown').map((fault) => fault.name.replace(/^the /, '')))} ${many('shown') ? 'are' : 'is'} not this lot’s.`)
  }
  if (of('seal').length) {
    sentences.push(`${names(of('seal'))} ${many('seal') ? 'don’t match their seals' : 'doesn’t match its seal'}.`)
  }
  if (of('break').length) sentences.push(`The log breaks at ${names(of('break'))}.`)
  if (of('late').length) sentences.push(`${names(of('late'))} ${many('late') ? 'break' : 'breaks'} the timing rules.`)
  if (of('seller').length) {
    sentences.push(`${names(of('seller'))} ${many('seller') ? 'are' : 'is'} from the seller.`)
  }
  if (of('result').length) sentences.push(resultSentence(log))
  return sentences.map((sentence) => sentence[0]!.toUpperCase() + sentence.slice(1)).join(' ')
}

function resultSentence(log: SavedLog) {
  const file: unknown = log
  const entries: unknown = typeof file === 'object' && file !== null ? (file as SavedLog).entries : undefined
  const last: unknown = Array.isArray(entries) ? entries.at(-1) : undefined
  const isData = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null
  const closed = isData(last) && isData(last.data) ? last.data : undefined
  const recorded =
    (log.winner ?? null) === (closed?.winner ?? null) && (log.price ?? null) === (closed?.price ?? null)
  return recorded
    ? 'The closed entry’s winner and price aren’t what the rules give.'
    : 'The recorded winner and price don’t match the closed entry.'
}

/** "Check failed at bid 6." over the bid log. */
export function failedAt(faults: readonly Fault[]) {
  const entries = faults.filter((fault) => fault.seq !== null)
  return entries.length ? `Check failed at ${names(entries)}.` : 'Check failed.'
}

/** "bid 6", "bids 6 and 8", or "bid 3 and the closed entry". */
export function names(faults: readonly Fault[]) {
  const bids = faults.flatMap((fault) => (fault.bid === null ? [] : [String(fault.bid)]))
  const others = faults.filter((fault) => fault.bid === null).map((fault) => fault.name)
  const parts: string[] = []
  if (bids.length === 1) parts.push(`bid ${bids[0]}`)
  if (bids.length > 1) parts.push(`bids ${list(bids)}`)
  return list([...parts, ...others])
}

const list = (items: string[]) => new Intl.ListFormat('en', { type: 'conjunction' }).format(items)
