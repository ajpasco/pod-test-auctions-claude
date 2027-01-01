'use client'

import { usePathname, useSearchParams } from 'next/navigation'
import { type ReactNode, useEffect, useEffectEvent, useRef, useState } from 'react'
import { BidLogDialog } from '@/components/bid-log/bid-log-dialog'
import { LogEntry } from '@/components/bid-log/log-entry'
import { Button } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import { SaveLog } from '@/components/save-log/save-log'
import { Tag } from '@/components/tag/tag'
import { getSavedLog } from '@/lib/api/bid-logs'
import type { Answer } from '@/lib/api/client'
import type { LotOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { CHECKS, passes, type Shown, type Verdict, verify } from '@/lib/verify/checks'
import { listed, listedLabel } from '@/lib/verify/explain'
import { type RevealedMaximum, revealedMaximums } from '@/lib/verify/maximums'
import type { SavedLog } from '@/lib/verify/types'
import { entryFaults, explain, type Fault } from './faults'
import styles from './verify-result.module.css'

/** Asks a closed lot's address to open its verified result, as the lost email does (BUG-162). */
export const VERIFY_QUERY = 'verify'

type Step =
  | { name: 'checking' }
  | { name: 'checked'; lot: LotOut; verdict: Verdict; log: SavedLog; maximums: RevealedMaximum[] }
  | { name: 'unread'; message: string }
  /** A failed check's faults, for the log to mark, and the copy that was checked. */
  | { name: 'log'; lot: LotOut; failure?: Fault[]; log: SavedLog }

interface Props {
  lot: LotOut
  /** The main action, as on a sold lot. */
  primary?: boolean
}

/**
 * **Verify result** on a closed lot. It fetches the saved log once and runs every check in this
 * browser, so no server says whether the result passes (REQ-10 AC4).
 */
export function VerifyResult({ lot, primary = false }: Props) {
  // The lot's own address with ?verify, as the lost email links it, opens the result at once
  // (REQ-7 AC2). Without it, the address opens the lot as before.
  const pathname = usePathname()
  const query = useSearchParams()
  const [open, setOpen] = useState(() => pathname === `/lots/${lot.lot_number}` && query.has(VERIFY_QUERY))
  return (
    <>
      <Button kind={primary ? 'primary' : 'secondary'} wide={primary} onClick={() => setOpen(true)}>
        Verify result
      </Button>
      {open && (
        <VerifyChecks
          about={`${lot.title} · Lot ${lot.lot_number}`}
          load={() => Promise.resolve({ ok: true, data: lot })}
          onClose={() => setOpen(false)}
        />
      )}
    </>
  )
}

interface ChecksProps {
  /** The lot's title and number, shown while the lot is still loading. */
  about: string
  /** The lot as the API shows it, which the checks compare with the saved log. */
  load: () => Promise<Answer<LotOut>>
  onClose: () => void
}

/**
 * The checks of **Verify result**, from "Checking the result" on. They start as soon as it is
 * rendered. Stop rendering it to close it: a run closed early shows nothing.
 */
export function VerifyChecks({ about, load, onClose }: ChecksProps) {
  const [step, setStep] = useState<Step>({ name: 'checking' })
  // Each run's number, so that a run closed early does not show its result.
  const run = useRef(0)

  async function check() {
    const mine = ++run.current
    const found = await load()
    if (mine !== run.current) return
    if (!found.ok) return setStep({ name: 'unread', message: found.message })
    const lot = found.data
    const answer = await getSavedLog(lot.auction_id)
    if (mine !== run.current) return
    if (!answer.ok) return setStep({ name: 'unread', message: answer.message })
    const log = answer.data as unknown as SavedLog
    // The file must be this lot's, with the result this page shows, and every check runs (BUG-181).
    const verdict = await verify(log, shown(lot))
    // A Sold lot's maximums, once revealed, from a file that is this lot's (BUG-194). A cancelled
    // lot's stay sealed (REQ-10 AC13).
    const ours = !verdict.faults.some((fault) => fault.why === 'shown')
    const maximums = lot.status === 'sold' && !verdict.sealed && ours ? await revealedMaximums(log) : []
    if (mine === run.current) setStep({ name: 'checked', lot, verdict, log, maximums })
  }

  function again() {
    setStep({ name: 'checking' })
    void check()
  }

  // Once, when it opens, though React runs an effect twice in development. A later run is
  // **Try again**.
  const first = useRef(true)
  const opened = useEffectEvent(() => void check())
  useEffect(() => {
    if (first.current) opened()
    first.current = false
  }, [])

  return (
    <>
      {step.name === 'checking' && (
        // No close button while the checks run, as v-checking draws it. Escape still closes it.
        <Dialog title="Checking the result" closeButton={false} onClose={onClose}>
          <p className={styles.about}>{about}</p>
          <p className={styles.running} role="status">
            <span className={styles.spinner} aria-hidden="true" />
            Running the checks in your browser
          </p>
        </Dialog>
      )}
      {step.name === 'unread' && (
        <Dialog title="Checking the result" onClose={onClose}>
          <p className={styles.about}>{about}</p>
          <div className={styles.disagree}>
            <Message kind="bad">{step.message}</Message>
          </div>
          <div className={styles.actions}>
            <Button kind="primary" onClick={again}>
              Try again
            </Button>
          </div>
        </Dialog>
      )}
      {step.name === 'checked' && (
        <Result
          lot={step.lot}
          about={about}
          verdict={step.verdict}
          log={step.log}
          maximums={step.maximums}
          explained={explain(step.verdict.faults, step.log)}
          onClose={onClose}
          onLog={() =>
            setStep({
              name: 'log',
              lot: step.lot,
              log: step.log,
              failure: step.verdict.passed ? undefined : entryFaults(step.verdict),
            })
          }
        />
      )}
      {step.name === 'log' && (
        // The log shown is the copy the checks read, not one fetched again (BUG-181).
        <BidLogDialog lot={step.lot} failure={step.failure} file={step.log} onClose={onClose} />
      )}
    </>
  )
}

/** What this page shows of the lot, for the checks to compare with the file. */
function shown(lot: LotOut): Shown {
  const sold = lot.status === 'sold'
  return {
    lot: lot.lot_number,
    status: lot.status,
    winner: sold ? lot.winner_bidder_number : null,
    price: sold ? lot.price_cents : null,
  }
}

interface ResultProps {
  lot: LotOut
  about: string
  verdict: Verdict
  /** The copy the checks read, which **Save log** saves. */
  log: SavedLog
  /** Each bid's revealed maximum, newest first, and whether it matches its seal. */
  maximums: RevealedMaximum[]
  /** What the failed checks found, entry by entry. */
  explained: string
  onClose: () => void
  onLog: () => void
}

/** What the checks found. A failed check names the entries it found fault with (REQ-10 AC11). */
function Result({ lot, about, verdict, log, maximums, explained, onClose, onLog }: ResultProps) {
  const verified = CHECKS.every((check) => passes(verdict, check))
  const unsold = lot.status === 'unsold'
  // An Unsold result shows the two checks a log with no bids can fail, and any other that fails
  // (REQ-10 AC9).
  const shown = listed(verdict, unsold)
  return (
    <Dialog title={verified ? 'Result verified' : 'Check failed'} onClose={onClose}>
      <p className={styles.about}>{unsold ? `${about} · Unsold` : about}</p>
      {!verified ? (
        <div className={styles.disagree}>
          <Message kind="bad">
            {`The log and the recorded result disagree. ${explained}`.trim()}
          </Message>
        </div>
      ) : verdict.winner === null ? (
        <div className={styles.disagree}>
          <Message>No bids, so there is no winner or price.</Message>
        </div>
      ) : (
        <dl className={styles.pairs}>
          <Pair term="Winner">Bidder {verdict.winner}</Pair>
          <Pair term="Final price">{amount(verdict.price)}</Pair>
          <Pair term="Winning maximum">{amount(verdict.winningMaximum)}</Pair>
          {verdict.runnerUpMaximum !== null && (
            <>
              <Pair term="Runner-up’s maximum">{amount(verdict.runnerUpMaximum)}</Pair>
              <Pair term="Increment">{amount(verdict.increment)}</Pair>
            </>
          )}
        </dl>
      )}
      <ul className={styles.checks} aria-label="Checks">
        {shown.map((check) => (
          <li key={check}>
            {listedLabel(check, verdict, unsold)}
            {/* A check that did not run is never shown as passing. */}
            {!passes(verdict, check) ? (
              <Tag kind="bad" icon="x">
                Fail
              </Tag>
            ) : (
              <Tag kind="good" icon="check">
                Pass
              </Tag>
            )}
          </li>
        ))}
      </ul>
      {maximums.length > 0 && <Maximums maximums={maximums} />}
      {unsold && verified && <UnsoldLog log={log} />}
      <FinalFingerprint log={log} />
      <div className={styles.actions}>
        <Button kind="primary" onClick={onLog}>
          View bid log
        </Button>
        <SaveLog auctionId={lot.auction_id} lotNumber={lot.lot_number} checked={log} />
      </div>
    </Dialog>
  )
}

/** Each revealed maximum, newest first, and whether it matches its seal, as v-result draws it. A
 * bad one shows "No match", as the bid log marks it (v-log-failed). */
function Maximums({ maximums }: { maximums: RevealedMaximum[] }) {
  return (
    <>
      <h3 className={styles.heading}>Revealed maximums</h3>
      <ol className={styles.maximums} aria-label="Revealed maximums">
        {maximums.map((row) => (
          <li key={row.bid}>
            <span>
              Bid {row.bid} · Bidder {row.bidder}
            </span>
            <b>{amount(row.maximum)}</b>
            {row.matches ? (
              <Tag kind="good" icon="check">
                Matches its seal
              </Tag>
            ) : (
              <Tag kind="bad" icon="x">
                No match
              </Tag>
            )}
          </li>
        ))}
      </ol>
    </>
  )
}

/** An Unsold result's log, newest first: it has only its opened and closed entries (REQ-10 AC9). */
function UnsoldLog({ log }: { log: SavedLog }) {
  const entries = [...log.entries].reverse()
  return (
    <>
      <h3 className={styles.heading}>Bid log</h3>
      <ol className={styles.log} aria-label="Bid log">
        {entries.map((entry) => (
          <LogEntry key={entry.seq} entry={entry} />
        ))}
      </ol>
    </>
  )
}

/**
 * The log's final fingerprint beside its public copy, outside the app, which must give the same one
 * (REQ-10 AC7). Until the copy exists, it says so.
 */
function FinalFingerprint({ log }: { log: SavedLog }) {
  const final = log.entries.at(-1)?.hash
  if (!log.public_copy_url || !final) {
    return (
      <p className={styles.fingerprint}>
        <b>Final fingerprint</b>
        <span>Not published yet.</span>
      </p>
    )
  }
  return (
    <>
      <p className={styles.fingerprint}>
        <b>Final fingerprint</b>
        <span className={styles.hash}>{final}</span>
      </p>
      <p className={styles.same}>
        The public copy’s final fingerprint must be the same. If it differs, this log was changed
        after it was published.
      </p>
      <p className={styles.compare}>
        <a className={styles.link} href={log.public_copy_url} target="_blank" rel="noreferrer">
          Compare with the public copy
        </a>
      </p>
    </>
  )
}

function Pair({ term, children }: { term: string; children: ReactNode }) {
  return (
    <div>
      <dt>{term}</dt>
      <dd>{children}</dd>
    </div>
  )
}

const amount = (cents: number | null) => (cents === null ? '–' : formatPrice(cents))
