'use client'

import { type RefObject, useEffect, useId, useRef, useState } from 'react'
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
  useClearOfClose(list, bids.length)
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
 * Narrows the list while it sits level with its dialog's Close, which on a phone stays pinned over
 * the scrolling content, so no row passes under it. Elsewhere the rows keep the full width the
 * mockup draws (BUG-360). Checked as the dialog scrolls or resizes and as rows come. The class is
 * set in the scroll event itself, so it applies in the same frame as the scroll.
 */
function useClearOfClose(list: RefObject<HTMLOListElement | null>, rows: number) {
  useEffect(() => {
    const element = list.current
    const dialog = element?.closest('dialog')
    const close = dialog?.querySelector(':scope > * > button[aria-label="Close"]')
    if (!element || !dialog || !close) return
    const measure = () => {
      const [list, button] = [element.getBoundingClientRect(), close.getBoundingClientRect()]
      element.classList.toggle(styles.underClose, list.top < button.bottom && list.bottom > button.top)
    }
    measure()
    // Scrolling does not bubble, so the dialog listens as it goes down to the content.
    dialog.addEventListener('scroll', measure, { capture: true, passive: true })
    const watcher = new ResizeObserver(measure)
    watcher.observe(element)
    watcher.observe(dialog)
    return () => {
      dialog.removeEventListener('scroll', measure, { capture: true })
      watcher.disconnect()
    }
  }, [list, rows])
}
