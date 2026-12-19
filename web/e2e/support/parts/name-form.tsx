'use client'

import { type FormEvent, useState } from 'react'
import { Button } from '@/components/button/button'
import { TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { readMe } from '@/lib/api/generated/sdk.gen'

/** The smallest form that calls the API. The tests decide how the call is answered. */
export function NameForm() {
  const [busy, setBusy] = useState(false)
  const [answer, setAnswer] = useState<Answer<unknown>>()
  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setAnswer(await call((options) => readMe(options)))
    setBusy(false)
  }
  return (
    <form onSubmit={submit}>
      <TextField label="Typed value" />
      {answer && !answer.ok && <Message kind="bad">{answer.message}</Message>}
      <Button type="submit" kind="primary" busy={busy}>
        Send
      </Button>
    </form>
  )
}
