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
}

/** Downloads the whole log as a JSON file, as the verifier reads it (REQ-10 AC5). */
export function SaveLog({ auctionId, lotNumber }: Props) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string>()

  async function save() {
    setBusy(true)
    setProblem(undefined)
    const answer = await getSavedLog(auctionId)
    setBusy(false)
    if (!answer.ok) return setProblem(answer.message)
    const file = new Blob([`${JSON.stringify(answer.data, null, 2)}\n`], { type: 'application/json' })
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
