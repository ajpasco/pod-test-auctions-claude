'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, useState } from 'react'
import { Button } from '@/components/button/button'
import { TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { askForPasswordReset } from '@/lib/api/generated/sdk.gen'
import type { PasswordResetOut } from '@/lib/api/generated/types.gen'
import styles from './password-reset.module.css'

/** `csrfToken` is the session's, when someone is signed in. */
export function ForgotPasswordForm({ csrfToken }: { csrfToken?: string }) {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [answer, setAnswer] = useState<Answer<PasswordResetOut>>()
  const emailError = answer && !answer.ok ? answer.fields.email : undefined

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setAnswer(undefined)
    const given = await call((options) =>
      askForPasswordReset({ ...options, headers: { 'X-CSRF-Token': csrfToken }, body: { email } }),
    )
    // Someone signed in or out meanwhile, in another tab. The next try has the right token.
    if (!given.ok && given.code === 'wrong_csrf_token') router.refresh()
    setAnswer(given)
    setBusy(false)
  }

  return (
    // The API's message shows beside the field, not the browser's own.
    <form onSubmit={submit} noValidate>
      {answer && !answer.ok && !emailError && <Message kind="bad">{answer.message}</Message>}
      <TextField
        label="Email"
        type="email"
        autoComplete="email"
        error={emailError}
        value={email}
        onChange={(event) => setEmail(event.target.value)}
      />
      <div className={styles.actions}>
        <Button type="submit" kind="primary" wide busy={busy}>
          Email me a link
        </Button>
      </div>
      {answer?.ok && <Message kind="good">{answer.data.message}</Message>}
    </form>
  )
}
