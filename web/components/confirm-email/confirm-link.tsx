'use client'

import { useRouter } from 'next/navigation'
import { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { confirmEmail, resendEmailConfirmation } from '@/lib/api/generated/sdk.gen'

interface Props {
  /** The one in the emailed link. */
  token: string
  /** The session's, when someone is signed in. */
  csrfToken?: string
}

/**
 * Uses an emailed link as soon as the page is open. The browser does it, not the server, so a mail
 * app that only fetches the page does not use the link up.
 */
export function ConfirmLink({ token, csrfToken }: Props) {
  const router = useRouter()
  const [stage, setStage] = useState<'confirming' | 'failed' | 'expired' | 'asked'>('confirming')
  const [problem, setProblem] = useState<string>()
  const [busy, setBusy] = useState(false)
  const started = useRef(false)
  const request = { headers: { 'X-CSRF-Token': csrfToken }, body: { token } }

  function explain(answer: Extract<Answer<unknown>, { ok: false }>) {
    setProblem(answer.message)
    // Someone signed in or out meanwhile, in another tab. The next try has the right token.
    if (answer.code === 'wrong_csrf_token') router.refresh()
  }

  async function confirm() {
    const answer = await call((options) => confirmEmail({ ...options, ...request }))
    if (answer.ok) {
      router.replace('/?email=confirmed')
      // Pages already loaded were an unconfirmed person's.
      router.refresh()
    } else if (answer.code === 'confirmation_expired') {
      setStage('expired')
    } else {
      explain(answer)
      setStage('failed')
    }
  }

  async function sendAgain() {
    setBusy(true)
    setProblem(undefined)
    const answer = await call((options) => resendEmailConfirmation({ ...options, ...request }))
    if (answer.ok) setStage('asked')
    else explain(answer)
    setBusy(false)
  }

  useEffect(() => {
    // Once, though React runs an effect twice in development.
    if (started.current) return
    started.current = true
    void confirm()
  })

  return (
    <div aria-live="polite">
      {stage === 'confirming' && (
        <EmptyState fills icon="mail" title="Confirming your email" text="This takes a moment." />
      )}
      {stage === 'failed' && (
        <>
          <Message kind="bad">{problem}</Message>
          <EmptyState fills icon="mail" title="Confirm your email" text="We couldn't check your link just now.">
            <Button
              kind="primary"
              onClick={() => {
                setProblem(undefined)
                setStage('confirming')
                void confirm()
              }}
            >
              Try again
            </Button>
          </EmptyState>
        </>
      )}
      {stage === 'expired' && (
        <>
          {problem && <Message kind="bad">{problem}</Message>}
          <EmptyState
            fills
            icon="clock"
            title="This link won't work"
            text="This confirmation link has been used or has expired. Links work once, for 24 hours."
          >
            <Button kind="primary" busy={busy} onClick={sendAgain}>
              Send again
            </Button>
          </EmptyState>
        </>
      )}
      {stage === 'asked' && (
        // It cannot say whether the link was real, or whose it was.
        <EmptyState
          fills
          icon="mail"
          title="Check your email"
          text="If this link was for an account, a new one is on its way. Open it within 24 hours."
        />
      )}
    </div>
  )
}
