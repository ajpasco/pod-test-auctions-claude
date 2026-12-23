'use client'

import { type ReactNode, useRef, useState } from 'react'
import { BidLogDialog } from '@/components/bid-log/bid-log-dialog'
import { Button } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import { SaveLog } from '@/components/save-log/save-log'
import { Tag } from '@/components/tag/tag'
import { getSavedLog } from '@/lib/api/bid-logs'
import type { LotOut } from '@/lib/api/generated/types.gen'
import { formatPrice } from '@/lib/format'
import { type Check, CHECKS, type Verdict, verify } from '@/lib/verify/checks'
import type { SavedLog } from '@/lib/verify/types'
import { explain, type Fault, findFaults } from './faults'
import styles from './verify-result.module.css'

type Step =
  | { name: 'closed' }
  | { name: 'checking' }
  | { name: 'checked'; verdict: Verdict; faults: Fault[]; log: SavedLog }
  | { name: 'unread'; message: string }
  /** A failed check's faults, for the log to mark. */
  | { name: 'log'; failure?: Fault[] }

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
  const [step, setStep] = useState<Step>({ name: 'closed' })
  // Each run's number, so that a run closed early does not show its result.
  const run = useRef(0)

  async function start() {
    const mine = ++run.current
    setStep({ name: 'checking' })
    const answer = await getSavedLog(lot.auction_id)
    if (mine !== run.current) return
    if (!answer.ok) return setStep({ name: 'unread', message: answer.message })
    const log = answer.data as unknown as SavedLog
    const verdict = await verify(log)
    const faults = verdict.passed ? [] : await findFaults(log, verdict.failed)
    if (mine === run.current) setStep({ name: 'checked', verdict, faults, log })
  }

  function close() {
    run.current++
    setStep({ name: 'closed' })
  }

  const about = `${lot.title} · Lot ${lot.lot_number}`
  return (
    <>
      <Button kind={primary ? 'primary' : 'secondary'} wide={primary} onClick={start}>
        Verify result
      </Button>
      {step.name === 'checking' && (
        <Dialog title="Checking the result" onClose={close}>
          <p className={styles.about}>{about}</p>
          <p className={styles.running} role="status">
            <span className={styles.spinner} aria-hidden="true" />
            Running the checks in your browser
          </p>
        </Dialog>
      )}
      {step.name === 'unread' && (
        <Dialog title="Checking the result" onClose={close}>
          <p className={styles.about}>{about}</p>
          <div className={styles.disagree}>
            <Message kind="bad">{step.message}</Message>
          </div>
          <div className={styles.actions}>
            <Button kind="primary" onClick={start}>
              Try again
            </Button>
          </div>
        </Dialog>
      )}
      {step.name === 'checked' && (
        <Result
          lot={lot}
          about={about}
          verdict={step.verdict}
          explained={explain(step.faults, step.log)}
          onClose={close}
          onLog={() =>
            setStep({ name: 'log', failure: step.verdict.passed ? undefined : step.faults })
          }
        />
      )}
      {step.name === 'log' && <BidLogDialog lot={lot} failure={step.failure} onClose={close} />}
    </>
  )
}

interface ResultProps {
  lot: LotOut
  about: string
  verdict: Verdict
  /** What the failed checks found, entry by entry. */
  explained: string
  onClose: () => void
  onLog: () => void
}

/** What the checks found. A failed check names the entries it found fault with (REQ-10 AC11). */
function Result({ lot, about, verdict, explained, onClose, onLog }: ResultProps) {
  return (
    <Dialog title={verdict.passed ? 'Result verified' : 'Check failed'} onClose={onClose}>
      <p className={styles.about}>{about}</p>
      {!verdict.passed ? (
        <div className={styles.disagree}>
          <Message kind="bad">
            {`The log and the recorded result disagree. ${explained}`.trim()}
          </Message>
        </div>
      ) : verdict.winner === null ? (
        <div className={styles.disagree}>
          <Message>No bids, so there is no winner.</Message>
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
        {CHECKS.map((check) => (
          <li key={check}>
            {label(check, verdict.bids)}
            {verdict.failed.includes(check) ? (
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
      {/* STR-37 publishes the final fingerprint and links to the public copy. */}
      <p className={styles.fingerprint}>
        <b>Final fingerprint</b>
        <span>Not published yet.</span>
      </p>
      <div className={styles.actions}>
        <Button kind="primary" onClick={onLog}>
          View bid log
        </Button>
        <SaveLog auctionId={lot.auction_id} lotNumber={lot.lot_number} />
      </div>
    </Dialog>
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

function label(check: Check, bids: number) {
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
