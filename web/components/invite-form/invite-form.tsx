'use client'

import { type FormEvent, useState } from 'react'
import { Button } from '@/components/button/button'
import { TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { invite } from '@/lib/api/generated/sdk.gen'
import type { InviteOut } from '@/lib/api/generated/types.gen'
import styles from './invite-form.module.css'

/** `csrfToken` is the one of the admin's session. */
export function InviteForm({ csrfToken }: { csrfToken: string }) {
  const [email, setEmail] = useState('')
  const [busy, setBusy] = useState(false)
  const [answer, setAnswer] = useState<Answer<InviteOut>>()
  const fieldError = answer?.ok === false ? answer.fields.email : undefined

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setAnswer(undefined)
    setAnswer(
      await call((options) =>
        invite({ ...options, headers: { 'X-CSRF-Token': csrfToken }, body: { email } }),
      ),
    )
    setBusy(false)
  }

  return (
    <div className={styles.narrow}>
      <h1>Invite a person</h1>
      {/* The API's message shows beside the field, not the browser's own. */}
      <form onSubmit={submit} noValidate>
        <TextField
          label="Email"
          type="email"
          autoComplete="off"
          hint="The link works once, for 7 days."
          error={fieldError}
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <div className={styles.actions}>
          <Button type="submit" kind="primary" busy={busy}>
            Send invite
          </Button>
        </div>
      </form>
      {answer?.ok && <Message kind="good">Invite sent to {answer.data.email}.</Message>}
      {answer?.ok === false && !fieldError && (
        <Message kind="bad" icon={answer.code === 'too_many_invites' ? 'clock' : undefined}>
          {answer.message}
        </Message>
      )}
    </div>
  )
}
