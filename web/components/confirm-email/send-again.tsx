'use client'

import { useState } from 'react'
import { Button } from '@/components/button/button'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { sendEmailConfirmation } from '@/lib/api/generated/sdk.gen'
import styles from './send-again.module.css'

/** Emails the signed-in person a new link. It goes in a row of actions. */
export function SendAgain({ csrfToken }: { csrfToken: string }) {
  const [busy, setBusy] = useState(false)
  const [answer, setAnswer] = useState<Answer<unknown>>()

  async function send() {
    setBusy(true)
    setAnswer(undefined)
    setAnswer(
      await call((options) =>
        sendEmailConfirmation({ ...options, headers: { 'X-CSRF-Token': csrfToken } }),
      ),
    )
    setBusy(false)
  }

  return (
    <>
      <Button busy={busy} onClick={send}>
        Send again
      </Button>
      {answer && (
        <div className={styles.result}>
          <Message kind={answer.ok ? 'good' : 'bad'}>
            {answer.ok ? 'We sent a new link.' : answer.message}
          </Message>
        </div>
      )}
    </>
  )
}
