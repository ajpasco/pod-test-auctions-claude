'use client'

import { type FormEvent, useEffect, useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { TextField } from '@/components/field/field'
import { getSavedLog } from '@/lib/api/bid-logs'
import type { ReceiptOut, SavedReceiptOut } from '@/lib/api/generated/types.gen'
import { getReceipt } from '@/lib/api/receipts'
import { checkReceipt, type ReceiptVerdict, type Verdict, verify } from '@/lib/verify/checks'
import type { SavedLog } from '@/lib/verify/types'
import { ReceiptFound } from './receipt-found'
import styles from './receipt-check.module.css'

export const emptyCode = 'Enter a receipt code.'

interface Props {
  /** The signed-in bidder's own receipts, newest first. None for a visitor. */
  saved: SavedReceiptOut[]
  /** A code to check at once, from a receipt's **Check receipt**. */
  given?: string
}

/** What was found: the receipt, the saved log it was checked against, and what the checks found. */
export interface Checked {
  receipt: ReceiptOut
  log: SavedLog
  verdict: ReceiptVerdict
  /** Every check of the whole file, once the auction has closed: a failed one says the log and the
   * recorded result disagree, though the receipt's own entry checks out (BUG-250). */
  result?: Verdict
  /** When it was read, for the time to close. */
  now: number
}

/**
 * **Verify a bid**: a receipt code, typed or picked from the bidder's own, is looked up and then
 * checked in this browser against the auction's saved log, so no server says it passes (REQ-10 AC6).
 */
export function ReceiptCheck({ saved, given }: Props) {
  const [code, setCode] = useState(given ?? '')
  const [error, setError] = useState<string>()
  const [busy, setBusy] = useState(false)
  const [checked, setChecked] = useState<Checked>()
  // Each check's number, so that only the latest shows.
  const run = useRef(0)

  async function check(typed: string) {
    const mine = ++run.current
    const wanted = typed.trim()
    setChecked(undefined)
    if (!wanted) return setError(emptyCode)
    setError(undefined)
    setBusy(true)
    const found = await getReceipt(wanted)
    const log = found.ok ? await getSavedLog(found.data.auction_id) : undefined
    if (mine !== run.current) return
    setBusy(false)
    // The code stays in the field, with the API's message or the shared one beside it (rule 18).
    if (!found.ok) return setError(found.message)
    if (!log?.ok) return setError(log?.message)
    const receipt = found.data
    const file = log.data as unknown as SavedLog
    const verdict = await checkReceipt(file, receipt.code, { lot: receipt.lot_number, status: receipt.status })
    const closed = receipt.status === 'sold' || receipt.status === 'unsold'
    const result = closed ? await verify(file) : undefined
    if (mine === run.current) setChecked({ receipt, log: file, verdict, result, now: Date.now() })
  }

  // A receipt's **Check receipt** opens this page with its code, checked at once.
  const first = useRef(given)
  useEffect(() => {
    if (first.current) void check(first.current)
    first.current = undefined
  }, [])

  function submit(event: FormEvent) {
    event.preventDefault()
    void check(code)
  }

  function pick(picked: string) {
    setCode(picked)
    void check(picked)
  }

  return (
    <div className={styles.page}>
      <h1 className={styles.title}>Verify a bid</h1>
      <p className={styles.about}>Enter a receipt code to find its entry in the public log.</p>
      <form onSubmit={submit} noValidate className={styles.form}>
        <TextField
          label="Receipt code"
          hint="A number, a hyphen and 12 characters."
          placeholder="1-4b19e7e99b7c"
          autoComplete="off"
          spellCheck={false}
          error={error}
          value={code}
          onChange={(event) => setCode(event.target.value)}
        />
        <div className={styles.actions}>
          <Button type="submit" kind="primary" busy={busy}>
            Check receipt
          </Button>
        </div>
      </form>
      {saved.length > 0 && (
        <section className={styles.saved} aria-labelledby="your-receipts">
          <h2 id="your-receipts" className={styles.heading}>
            Your receipts
          </h2>
          <ul aria-label="Your receipts" className={styles.list}>
            {saved.map((receipt) => (
              <li key={receipt.code} className={styles.row}>
                <div className={styles.what}>
                  <b>{receipt.title}</b>
                  <p className={styles.code}>{receipt.code}</p>
                </div>
                <Button onClick={() => pick(receipt.code)} aria-label={`Check ${receipt.code}`}>
                  Check
                </Button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {checked && <ReceiptFound checked={checked} onClose={() => setChecked(undefined)} />}
    </div>
  )
}
