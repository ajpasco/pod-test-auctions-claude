'use client'

import { useLocalTime } from '@/components/admin-log/local-time'
import type { LogEntryOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { receiptCode } from '@/lib/verify/fingerprints'
import styles from './bid-log.module.css'

/** One entry: what happened and who, the bid's maximum, its code and its time. */
export function LogEntry({ entry }: { entry: LogEntryOut }) {
  const { data, hash } = entry
  const time = number(entry.kind === 'opened' ? data.starts : data.time)
  return (
    <li className={styles.entry}>
      <span>{what(entry)}</span>
      <span className={styles.end}>{detail(entry)}</span>
      <span className={styles.code}>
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
          <b>Cancelled</b> · {data.by === 'seller' ? 'Seller' : 'Admin'}
        </>
      )
    // STR-27 and STR-33 give these their own details.
    case 'extended':
      return <b>Extended</b>
    case 'revealed':
      return <b>Revealed</b>
    case 'closed':
      return <b>Closed</b>
  }
}

function detail({ kind, data }: LogEntryOut) {
  if (kind === 'bid') return 'Sealed'
  const start = number(data.start)
  if (kind === 'opened' && start !== undefined) return `${formatPrice(start)} start`
  return null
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
