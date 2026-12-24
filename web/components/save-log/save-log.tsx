'use client'

import { useState } from 'react'
import { Button } from '@/components/button/button'
import { Icon } from '@/components/icon/icon'
import { Message } from '@/components/message/message'
import { getSavedLog } from '@/lib/api/bid-logs'
import styles from './save-log.module.css'

interface Props {
  auctionId: number
  lotNumber: number
  /** The copy the checks read. Saved as it is, so the file is the log that was checked (BUG-181). */
  checked?: unknown
}

/** Downloads the whole log as a JSON file, as the verifier reads it (REQ-10 AC5). */
export function SaveLog({ auctionId, lotNumber, checked }: Props) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string>()

  async function save() {
    if (checked !== undefined) return download(checked)
    setBusy(true)
    setProblem(undefined)
    const answer = await getSavedLog(auctionId)
    setBusy(false)
    if (!answer.ok) return setProblem(answer.message)
    download(answer.data)
  }

  function download(log: unknown) {
    const file = new Blob([`${JSON.stringify(log, null, 2)}\n`], { type: 'application/json' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(file)
    link.download = `lotline-${lotNumber}.json`
    link.click()
    URL.revokeObjectURL(link.href)
  }

  return (
    <>
      <Button busy={busy} onClick={save}>
        <Icon name="down" />
        Save log
      </Button>
      {problem && (
        <div className={styles.problem}>
          <Message kind="bad">{problem}</Message>
        </div>
      )}
    </>
  )
}
