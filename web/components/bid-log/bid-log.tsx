'use client'

import { useEffect, useState } from 'react'
import { Button } from '@/components/button/button'
import { Message } from '@/components/message/message'
import { SaveLog } from '@/components/save-log/save-log'
import { getLogPage } from '@/lib/api/bid-logs'
import type { Answer } from '@/lib/api/client'
import type { BidLogOut, LogEntryOut } from '@/lib/api/generated/types.gen'
import type { Why } from '@/components/verify-result/faults'
import styles from './bid-log.module.css'
import { LogEntry, type Revealed, revealedBids } from './log-entry'

interface Props {
  auctionId: number
  lotNumber: number
  /** Entries shown before the reader asks for earlier ones. All of the first page by default. */
  first?: number
  /** What the count below the log counts: bids, or every entry. */
  counts?: 'bids' | 'entries'
  /** The newest entries, when they were asked for before the log opened. */
  newest?: Answer<BidLogOut>
  /** Entries a failed check found fault with, by number, and why. */
  marks?: Map<number, Why>
}

interface Loaded {
  entries: LogEntryOut[]
  /** The next page starts before this entry. Null once the first entry is here. */
  earlierThan: number | null
  bidCount: number
  status: BidLogOut['status']
}

/** An auction's public log, newest entry first, with **Show earlier** and **Save log**. */
export function BidLog({
  auctionId,
  lotNumber,
  first = Infinity,
  counts = 'bids',
  newest,
  marks,
}: Props) {
  const [log, setLog] = useState(newest?.ok ? withPage(newest.data) : undefined)
  const [shown, setShown] = useState(first)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState(newest?.ok === false ? newest.message : undefined)
  // Counts the tries at the newest entries.
  const [attempt, setAttempt] = useState(0)

  async function load(before: number) {
    const answer = await getLogPage(auctionId, before)
    setBusy(false)
    if (!answer.ok) return setProblem(answer.message)
    setProblem(undefined)
    setLog((loaded) => withPage(answer.data, loaded))
    setShown(Infinity)
  }

  // The newest entries, once on opening. Earlier ones come page by page.
  useEffect(() => {
    if (newest && attempt === 0) return
    let isOpen = true
    void getLogPage(auctionId).then((answer) => {
      if (!isOpen) return
      setBusy(false)
      if (!answer.ok) return setProblem(answer.message)
      setProblem(undefined)
      setLog(withPage(answer.data))
    })
    return () => {
      isOpen = false
    }
  }, [auctionId, attempt, newest])

  function showEarlier() {
    if (!log) return
    if (shown < log.entries.length) return setShown(Infinity)
    if (log.earlierThan === null) return
    setBusy(true)
    void load(log.earlierThan)
  }

  function retry() {
    setBusy(true)
    if (log?.earlierThan) void load(log.earlierThan)
    else setAttempt((tries) => tries + 1)
  }

  if (!log) {
    if (!problem) return <p className={styles.count}>Loading the bid log…</p>
    return <Failed message={problem} busy={busy} retry={retry} />
  }
  const visible = log.entries.slice(0, shown)
  // The reveal is newer than every bid, so it has loaded before any of them shows.
  const revealed = revealedBids(log.entries)
  const hasEarlier = visible.length < log.entries.length || log.earlierThan !== null
  const total = log.entries[0]?.seq ?? 0
  return (
    <>
      <ol className={styles.log} aria-label="Bid log">
        {visible.map((entry) => (
          <LogEntry
            key={entry.seq}
            entry={entry}
            revealed={revealedFor(entry, revealed)}
            mark={marks?.get(entry.seq)}
          />
        ))}
      </ol>
      <p className={styles.count}>
        {counts === 'bids' ? bidsShown(visible, log.bidCount) : entriesShown(visible.length, total)}
        {log.status === 'live' && log.bidCount > 0 && ' Maximums are revealed after the close.'}
      </p>
      {problem && <Failed message={problem} busy={busy} retry={retry} />}
      <div className={styles.actions}>
        {hasEarlier && !problem && (
          <Button busy={busy} onClick={showEarlier}>
            {counts === 'bids' ? 'Show earlier bids' : 'Show earlier entries'}
          </Button>
        )}
        <SaveLog auctionId={auctionId} lotNumber={lotNumber} />
      </div>
    </>
  )
}

function revealedFor({ kind, data }: LogEntryOut, revealed: Map<number, Revealed>) {
  return kind === 'bid' && typeof data.bid === 'number' ? revealed.get(data.bid) : undefined
}

/** A page added after the entries already loaded, or the first page alone. */
function withPage(page: BidLogOut, loaded?: Loaded): Loaded {
  return {
    entries: [...(loaded?.entries ?? []), ...page.entries],
    earlierThan: page.earlier_than,
    bidCount: page.bid_count,
    status: page.status,
  }
}

/** The bids shown, as "Showing bids 47 to 28 of 47." */
function bidsShown(entries: LogEntryOut[], bidCount: number) {
  const bids = entries.flatMap(({ kind, data }) =>
    kind === 'bid' && typeof data.bid === 'number' ? [data.bid] : [],
  )
  if (bids.length === 0) return bidCount === 0 ? 'No bids yet.' : `${bidCount} bids.`
  const [newest, oldest] = [Math.max(...bids), Math.min(...bids)]
  if (newest === oldest) return `Showing bid ${newest} of ${bidCount}.`
  return `Showing bids ${newest} to ${oldest} of ${bidCount}.`
}

function entriesShown(shown: number, total: number) {
  if (total === 1) return 'Showing 1 entry.'
  if (shown >= total) return `Showing all ${total} entries.`
  return `Showing the last ${shown} of ${total} entries.`
}

function Failed({ message, busy, retry }: { message: string; busy: boolean; retry: () => void }) {
  return (
    <div className={styles.failed}>
      <Message kind="bad">{message}</Message>
      <Button kind="primary" busy={busy} onClick={retry}>
        Try again
      </Button>
    </div>
  )
}
