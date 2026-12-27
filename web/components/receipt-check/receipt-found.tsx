'use client'

import { type ReactNode, useMemo, useState } from 'react'
import { LocalTime } from '@/components/admin-log/local-time'
import { BidLogDialog } from '@/components/bid-log/bid-log-dialog'
import { LogEntry, revealedBids } from '@/components/bid-log/log-entry'
import { Button } from '@/components/button/button'
import { CopyCode } from '@/components/copy-code/copy-code'
import { Countdown } from '@/components/countdown/countdown'
import { Dialog } from '@/components/dialog/dialog'
import { useLive } from '@/components/live-provider/live-provider'
import { Message } from '@/components/message/message'
import { SaveLog } from '@/components/save-log/save-log'
import { Tag } from '@/components/tag/tag'
import { VerifyChecks } from '@/components/verify-result/verify-result'
import type { LogEntryOut, ReceiptOut } from '@/lib/api/generated/types.gen'
import { findLot } from '@/lib/api/lots'
import type { Verdict } from '@/lib/verify/checks'
import { explain } from '@/lib/verify/explain'
import type { SavedLog } from '@/lib/verify/types'
import { formatPrice } from '@/lib/format'
import type { Checked } from './receipt-check'
import styles from './receipt-found.module.css'

const statuses = {
  scheduled: 'Scheduled',
  live: 'Live',
  sold: 'Sold',
  unsold: 'Unsold',
  cancelled: 'Cancelled',
} satisfies Record<ReceiptOut['status'], string>

interface Props {
  checked: Checked
  onClose: () => void
}

/**
 * "Receipt found": what the checks in this browser found for the code. For a closed auction, the
 * fingerprint and seal checks, whether the bid won and its place in the log, which holds the code;
 * for a live one, its number, time, fingerprint check, time to close and the code to copy, with
 * other maximums sealed (REQ-10 AC6, AC8).
 */
export function ReceiptFound({ checked, onClose }: Props) {
  const { receipt, log, verdict, result, now } = checked
  const [reading, setReading] = useState(false)
  const [verifying, setVerifying] = useState(false)
  // The status and end follow the lot live, as the lot's own do (rule 23). The receipt shows no
  // price or bid count, so those two are only there for the live state's shape.
  const given = useMemo(() => ({ ...receipt, price_cents: 0, bid_count: 0 }), [receipt])
  const lot = useLive(given)
  const closed = lot.status === 'sold' || lot.status === 'unsold'
  const open = lot.status === 'live' || lot.status === 'scheduled'
  // Any failed check, of the receipt or of the whole file, says so (REQ-10 AC11, BUG-250).
  const failed = !verdict.fingerprint || verdict.seal === false || (result !== undefined && !result.passed)
  const about = `${receipt.title} · Lot ${receipt.lot_number}${lot.status === 'live' ? '' : ` · ${statuses[lot.status]}`}`
  if (reading) {
    // The log shown is the copy the checks read (BUG-181).
    return <BidLogDialog lot={lot} file={log} onClose={() => setReading(false)} />
  }
  if (verifying) {
    // The result's checks run here at once, without opening the lot, as v-receipt goes (BUG-251).
    return (
      <VerifyChecks
        about={`${receipt.title} · Lot ${receipt.lot_number}`}
        load={() => findLot(receipt.lot_number)}
        onClose={() => setVerifying(false)}
      />
    )
  }
  return (
    <Dialog title="Receipt found" onClose={onClose}>
      <p className={styles.about}>{about}</p>
      {!closed && (
        <dl className={styles.pairs}>
          <Pair term="Bid">{receipt.bid_number}</Pair>
          <Pair term="Recorded">
            <LocalTime time={receipt.accepted_at} />
          </Pair>
          {receipt.maximum_cents === null ? (
            <Pair term="Maximum">Sealed</Pair>
          ) : (
            <>
              <Pair term="Your maximum">{formatPrice(receipt.maximum_cents)}</Pair>
              <Pair term="Other maximums">Sealed</Pair>
            </>
          )}
          {open && (
            <Pair term="Time to close">
              <Countdown endsAt={lot.ends_at} now={now} />
            </Pair>
          )}
        </dl>
      )}
      <ul className={styles.checks} aria-label="Checks">
        <Check name="Fingerprint matches the log" passed={verdict.fingerprint} />
        {verdict.seal !== null && <Check name="Maximum matches its seal" passed={verdict.seal} />}
      </ul>
      {failed && (
        <div className={styles.outcome}>
          <Message kind="bad">
            <b>Check failed.</b> {disagree(closed, result, log)}
          </Message>
        </div>
      )}
      {!failed && verdict.outcome && (
        <div className={styles.outcome}>
          {verdict.outcome.won ? (
            <Message kind="good">This bid won at {formatPrice(verdict.outcome.price)}.</Message>
          ) : (
            <Message>
              This bid did not win. Bidder {verdict.outcome.winner} won at {formatPrice(verdict.outcome.price)}.
            </Message>
          )}
        </div>
      )}
      {closed && verdict.seq !== null && <Place entries={log.entries} seq={verdict.seq} />}
      {/* A closed receipt's code is in its marked entry, as v-receipt draws it, so the copy box is
          for the others, and for an entry the log does not hold. */}
      {(!closed || verdict.seq === null) && <CopyCode label="Receipt code" code={receipt.code} />}
      <div className={styles.actions}>
        <Button kind={closed ? 'primary' : 'secondary'} onClick={() => setReading(true)}>
          View bid log
        </Button>
        {closed ? (
          <Button onClick={() => setVerifying(true)}>Verify result</Button>
        ) : (
          <SaveLog auctionId={receipt.auction_id} lotNumber={receipt.lot_number} checked={log} />
        )}
      </div>
    </Dialog>
  )
}

/** What a failed check says: for a closed auction, that the log and its result disagree, and
 * where (REQ-10 AC11). */
function disagree(closed: boolean, result: Verdict | undefined, log: SavedLog) {
  if (!closed) return 'The log and this receipt disagree.'
  const where = result && !result.passed ? explain(result.faults, log) : ''
  return `The log and the recorded result disagree. ${where}`.trimEnd()
}

function Pair({ term, children }: { term: string; children: ReactNode }) {
  return (
    <div>
      <dt>{term}</dt>
      <dd>{children}</dd>
    </div>
  )
}

function Check({ name, passed }: { name: string; passed: boolean }) {
  return (
    <li>
      {name}
      {passed ? (
        <Tag kind="good" icon="check">
          Pass
        </Tag>
      ) : (
        <Tag kind="bad" icon="x">
          Fail
        </Tag>
      )}
    </li>
  )
}

/** The receipt's entry in the log, marked, between the entries beside it, newest first. The reveal
 * is left out: each bid shows its own revealed maximum, as "$790 maximum" (v-receipt, BUG-295). */
function Place({ entries, seq }: { entries: LogEntryOut[]; seq: number }) {
  const shown = entries.filter((entry) => entry.kind !== 'revealed')
  const at = shown.findIndex((entry) => entry.seq === seq)
  const near = shown.slice(Math.max(0, at - 1), at + 2).reverse()
  const revealed = revealedBids(entries)
  return (
    <>
      <h3 className={styles.heading}>Its place in the bid log</h3>
      <ol className={styles.log} aria-label="Its place in the bid log">
        {near.map((entry) => (
          <LogEntry
            key={entry.seq}
            entry={entry}
            receipt={entry.seq === seq}
            plain
            revealed={entry.kind === 'bid' ? revealed.get(entry.data.bid as number) : undefined}
          />
        ))}
      </ol>
    </>
  )
}
