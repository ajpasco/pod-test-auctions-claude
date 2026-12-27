'use client'

import { type ReactNode, useEffect, useState } from 'react'
import { useLocalTime } from '@/components/admin-log/local-time'
import { Tag } from '@/components/tag/tag'
import type { Why } from '@/components/verify-result/faults'
import type { LogEntryOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { receiptCode } from '@/lib/verify/fingerprints'
import { seal } from '@/lib/verify/seals'
import styles from './bid-log.module.css'

/** A bid's maximum and salt, as the reveal at the close gives them. */
export interface Revealed {
  maximum: number
  salt: string
}

/** Each revealed bid by its number, from whichever loaded entry reveals them. */
export function revealedBids(entries: LogEntryOut[]): Map<number, Revealed> {
  const found = new Map<number, Revealed>()
  for (const { kind, data } of entries) {
    if (kind !== 'revealed' || !Array.isArray(data.bids)) continue
    for (const each of data.bids) {
      if (typeof each !== 'object' || each === null || Array.isArray(each)) continue
      const { bid, maximum, salt } = each
      if (typeof bid === 'number' && typeof maximum === 'number' && typeof salt === 'string') {
        found.set(bid, { maximum, salt })
      }
    }
  }
  return found
}

interface Props {
  entry: LogEntryOut
  /** A bid's maximum and salt, once the close has revealed them. */
  revealed?: Revealed
  /** Why a failed check marks this entry. A bad seal shows by its maximum's "No match". */
  mark?: Why
  /** The entry of the receipt being checked, marked as the mockup's "Receipt found" marks it. */
  receipt?: boolean
  /**
   * A revealed maximum as "$790 maximum", as "Receipt found" draws it, where its own checks say
   * whether the seal matches. Otherwise it shows its match against the seal (REQ-10 AC9).
   */
  plain?: boolean
}

const marks: Record<Exclude<Why, 'seal'>, string> = {
  break: 'The log breaks here',
  result: 'Differs from the recorded result',
  late: 'After the end',
  seller: 'From the seller',
}

/** One entry: what happened and who, the bid's maximum, its code and its time. */
export function LogEntry({ entry, revealed, mark, receipt = false, plain = false }: Props) {
  const { data, hash } = entry
  const time = number(entry.kind === 'opened' ? data.starts : data.time)
  const marked = mark ? `${styles.entry} ${styles.mark}` : receipt ? `${styles.entry} ${styles.receipt}` : styles.entry
  let end: ReactNode = detail(entry)
  if (revealed && plain) end = `${formatPrice(revealed.maximum)} maximum`
  else if (revealed && typeof data.seal === 'string') end = <Maximum revealed={revealed} sealed={data.seal} />
  return (
    <li className={marked} data-marked={mark}>
      {receipt && !mark && (
        <span className={styles.all}>
          <Tag>This receipt</Tag>
        </span>
      )}
      {mark && mark !== 'seal' && (
        <span className={styles.all}>
          <Tag kind="bad" icon="x">
            {marks[mark]}
          </Tag>
        </span>
      )}
      {/* With nothing at its right, what happened takes the whole line, so "Cancelled · Removed by an
          admin" fits one line at 390, as b-cancelled draws it. The code stays on the left (BUG-289). */}
      {end === null ? (
        <span className={styles.all}>{what(entry)}</span>
      ) : (
        <>
          <span>{what(entry)}</span>
          <span className={styles.end}>{end}</span>
        </>
      )}
      {/* A receipt's entry holds its code, so "Receipt found" needs no copy box (BUG-251). */}
      <span className={styles.code} data-testid={receipt ? 'receipt-code' : undefined}>
        {entry.kind === 'bid' ? receiptCode(number(data.bid) ?? 0, hash) : hash.slice(0, 12)}
      </span>
      {time === undefined ? <span /> : <EntryTime time={time} />}
      {typeof data.reason === 'string' && <span className={styles.all}>{data.reason}</span>}
    </li>
  )
}

function what({ kind, data }: LogEntryOut) {
  switch (kind) {
    case 'bid':
      return (
        <>
          <b>Bid {number(data.bid)}</b> · Bidder {number(data.bidder)}
        </>
      )
    case 'opened':
      return (
        <>
          <b>Opened</b> · Seller
        </>
      )
    case 'cancelled':
      return (
        <>
          <b>Cancelled</b> · {data.by === 'seller' ? 'Seller' : 'Removed by an admin'}
        </>
      )
    // STR-27 gives this its own details.
    case 'extended':
      return <b>Extended</b>
    case 'revealed': {
      const count = Array.isArray(data.bids) ? data.bids.length : 0
      return (
        <>
          <b>Revealed</b> · {count} {count === 1 ? 'maximum' : 'maximums'}
        </>
      )
    }
    case 'closed': {
      const winner = number(data.winner)
      return (
        <>
          <b>Closed</b> · {winner === undefined ? 'No bids' : `Bidder ${winner} won`}
        </>
      )
    }
  }
}

function detail({ kind, data }: LogEntryOut) {
  if (kind === 'bid') return 'Sealed'
  const start = number(data.start)
  if (kind === 'opened' && start !== undefined) return `${formatPrice(start)} start`
  const price = number(data.price)
  if (kind === 'closed' && price !== undefined) return `${formatPrice(price)} price`
  // An unsold lot's closed entry, "Closed · No bids", says so at its right (BUG-165).
  if (kind === 'closed' && number(data.winner) === undefined) return 'Unsold'
  return null
}

/** A revealed maximum, and whether it matches the seal its bid published, worked out here. */
function Maximum({ revealed, sealed }: { revealed: Revealed; sealed: string }) {
  const { maximum, salt } = revealed
  const [matches, setMatches] = useState<boolean>()
  useEffect(() => {
    let isShown = true
    void seal(maximum, salt).then((found) => {
      if (isShown) setMatches(found === sealed)
    })
    return () => {
      isShown = false
    }
  }, [maximum, salt, sealed])
  return (
    <>
      <span>{formatPrice(maximum)}</span>
      {matches === true && <Tag kind="good">Matches</Tag>}
      {matches === false && (
        <Tag kind="bad" icon="x">
          No match
        </Tag>
      )}
    </>
  )
}

const number = (value: unknown) => (typeof value === 'number' ? value : undefined)

/** An entry's time, in milliseconds since 1970, in the reader's own time zone. */
function EntryTime({ time }: { time: number }) {
  const iso = new Date(time).toISOString()
  return (
    <time className={styles.time} dateTime={iso}>
      {useLocalTime(iso)}
    </time>
  )
}
