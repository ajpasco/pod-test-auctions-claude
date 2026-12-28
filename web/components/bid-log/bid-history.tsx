'use client'

import { type RefObject, useEffect, useId, useLayoutEffect, useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { Message } from '@/components/message/message'
import { getBidHistory, getLogPage } from '@/lib/api/bid-logs'
import type { Answer } from '@/lib/api/client'
import type { BidLogOut, LogEntryOut, LotOut } from '@/lib/api/generated/types.gen'
import { BidLogDialog } from './bid-log-dialog'
import styles from './bid-log.module.css'
import { LogEntry, revealedBids } from './log-entry'

interface Loaded {
  /** The bids, newest first, and on a closed lot the reveal before them. */
  entries: LogEntryOut[]
  /** The next four start before this entry. Null once the first bid is here. */
  earlierThan: number | null
}

type Lot = Pick<LotOut, 'auction_id' | 'lot_number' | 'status' | 'bid_count'>

/**
 * A lot's newest bids, four at a time, in its right column (REQ-24): each with its number, bidder,
 * "Sealed" or the revealed maximum, receipt code and time. The first four load again whenever the
 * lot's live bid count or status changes, so a new bid shows at the top and the close shows the
 * maximums.
 */
export function BidHistory({ lot }: { lot: Lot }) {
  const { auction_id: auctionId, bid_count: bidCount, status } = lot
  const heading = useId()
  const [loaded, setLoaded] = useState<Loaded>()
  const [problem, setProblem] = useState<string>()
  const [busy, setBusy] = useState(false)
  // Counts the tries at the newest bids.
  const [attempt, setAttempt] = useState(0)
  const [log, setLog] = useState<Answer<BidLogOut>>()
  const [opening, setOpening] = useState(false)

  useEffect(() => {
    let isShown = true
    void getBidHistory(auctionId).then((answer) => {
      if (!isShown) return
      setBusy(false)
      if (!answer.ok) return setProblem(answer.message)
      setProblem(undefined)
      setLoaded({ entries: answer.data.entries, earlierThan: answer.data.earlier_than })
    })
    return () => {
      isShown = false
    }
  }, [auctionId, bidCount, status, attempt])

  async function showEarlier(before: number) {
    setBusy(true)
    const answer = await getBidHistory(auctionId, before)
    setBusy(false)
    if (!answer.ok) return setProblem(answer.message)
    setProblem(undefined)
    setLoaded((shown) => ({
      entries: [...(shown?.entries ?? []), ...answer.data.entries],
      earlierThan: answer.data.earlier_than,
    }))
  }

  function retry() {
    setBusy(true)
    if (loaded?.earlierThan) void showEarlier(loaded.earlierThan)
    else setAttempt((tries) => tries + 1)
  }

  async function openLog() {
    if (opening) return
    setOpening(true)
    setLog(await getLogPage(auctionId))
    setOpening(false)
  }

  const bids = loaded?.entries.filter((entry) => entry.kind === 'bid') ?? []
  const revealed = revealedBids(loaded?.entries ?? [])
  const list = useRef<HTMLOListElement>(null)
  useClearOfClose(list, loaded)
  return (
    <>
    <section className={styles.history} aria-labelledby={heading}>
      <h3 id={heading}>Bid history</h3>
      {!loaded && !problem && <p className={styles.none}>Loading the bid history…</p>}
      {loaded && bids.length === 0 && (
        <p className={styles.none}>{status === 'unsold' ? 'No bids.' : 'No bids yet.'}</p>
      )}
      {bids.length > 0 && (
        <ol
          ref={list}
          className={styles.log}
          aria-labelledby={heading}
        >
          {bids.map((entry) => (
            <LogEntry
              key={entry.seq}
              entry={entry}
              revealed={typeof entry.data.bid === 'number' ? revealed.get(entry.data.bid) : undefined}
              plain
            />
          ))}
        </ol>
      )}
      {problem && (
        <div className={styles.failed}>
          <Message kind="bad">{problem}</Message>
          <Button kind="primary" busy={busy} onClick={retry}>
            Try again
          </Button>
        </div>
      )}
      {bids.length > 0 && (
        <div className={styles.more}>
          {loaded?.earlierThan != null && !problem && (
            <Button busy={busy} onClick={() => void showEarlier(loaded.earlierThan!)}>
              Show earlier bids
            </Button>
          )}
          <button type="button" className={styles.link} aria-busy={opening || undefined} onClick={openLog}>
            View bid log
          </button>
        </div>
      )}
    </section>
    {/* Outside the history, so the full log's entries are not counted as its own. */}
    {log && <BidLogDialog lot={lot} newest={log} onClose={() => setLog(undefined)} />}
    </>
  )
}

/**
 * Narrows each row while it sits level with its dialog's Close, which stays in the corner over the
 * scrolling content, so no row passes under it. The gap is measured from where Close is, so it
 * holds at every width. Rows that are not level keep the full width the mockup draws (BUG-360,
 * BUG-365). Checked as the dialog scrolls, as it or anything around the rows changes size, and
 * after every change to the rows, not only to their count: a live bid puts a new row at the top
 * and moves the others down without changing any size. The attribute is set in the scroll event
 * itself, and after a change to the rows before the browser paints, so it applies in the same
 * frame.
 */
function useClearOfClose(list: RefObject<HTMLOListElement | null>, rows: Loaded | undefined) {
  useLayoutEffect(() => {
    const element = list.current
    const dialog = element?.closest('dialog')
    const close = dialog?.querySelector(':scope > * > button[aria-label="Close"]')
    if (!element || !dialog || !close) return
    const measure = () => {
      const button = close.getBoundingClientRect()
      // Close's focus ring reaches 6 pixels past the button.
      const gap = Math.max(0, element.getBoundingClientRect().right - button.left + 6)
      element.style.setProperty('--close-gap', `${gap}px`)
      const level = [...element.children].map((row) => {
        const box = row.getBoundingClientRect()
        return box.top < button.bottom && box.bottom > button.top
      })
      level.forEach((under, index) => element.children[index].toggleAttribute('data-under-close', under))
    }
    measure()
    // Scrolling does not bubble, so the dialog listens as it goes down to the content.
    dialog.addEventListener('scroll', measure, { capture: true, passive: true })
    // Each box from the list up to the dialog, so a change in height above the rows counts too.
    const watcher = new ResizeObserver(measure)
    for (let box: Element | null = element; box && box !== dialog.parentElement; box = box.parentElement) {
      watcher.observe(box)
    }
    return () => {
      dialog.removeEventListener('scroll', measure, { capture: true })
      watcher.disconnect()
    }
  }, [list, rows])
}
