'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, useState } from 'react'
import { Button } from '@/components/button/button'
import { TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { completePasswordReset } from '@/lib/api/generated/sdk.gen'
import styles from './password-reset.module.css'

interface Props {
  /** The one in the emailed link. */
  token: string
  /** The session's, when someone is signed in. */
  csrfToken?: string
}

export function NewPasswordForm({ token, csrfToken }: Props) {
  const router = useRouter()
  const [password, setPassword] = useState('')
  const [again, setAgain] = useState('')
  const [busy, setBusy] = useState(false)
  const [refusal, setRefusal] = useState<Extract<Answer<unknown>, { ok: false }>>()
  const { password: passwordError, password_again: againError } = refusal?.fields ?? {}

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setRefusal(undefined)
    const answer = await call((options) =>
      completePasswordReset({
        ...options,
        headers: { 'X-CSRF-Token': csrfToken },
        body: { token, password, password_again: again },
      }),
    )
    if (answer.ok) {
      router.replace('/sign-in')
      // Pages already loaded may be a signed-in person's.
      router.refresh()
      return
    }
    // The page checks the link again, and says that it has expired.
    if (answer.code === 'reset_expired') {
      router.refresh()
      return
    }
    // Someone signed in or out meanwhile, in another tab. The next try has the right token.
    if (answer.code === 'wrong_csrf_token') router.refresh()
    setRefusal(answer)
    setBusy(false)
  }

  return (
    // The API's messages show beside the fields, not the browser's own.
    <form onSubmit={submit} noValidate>
      {refusal && !passwordError && !againError && <Message kind="bad">{refusal.message}</Message>}
      <TextField
        label="New password"
        // The message takes the hint's place.
        hint={passwordError ? undefined : 'At least 12 characters.'}
        error={passwordError}
        type="password"
        autoComplete="new-password"
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <TextField
        label="New password again"
        error={againError}
        type="password"
        autoComplete="new-password"
        value={again}
        onChange={(event) => setAgain(event.target.value)}
      />
      <div className={styles.actions}>
        <Button type="submit" kind="primary" wide busy={busy}>
          Save password
        </Button>
      </div>
    </form>
  )
}
