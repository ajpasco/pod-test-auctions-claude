'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, useEffect, useState } from 'react'
import { Button, ButtonLink } from '@/components/button/button'
import { TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { signIn } from '@/lib/api/generated/sdk.gen'
import styles from './sign-in-form.module.css'

/** `next` is where to go once signed in: one of this site's own paths. */
export function SignInForm({ next = '/' }: { next?: string }) {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [refusal, setRefusal] = useState<Extract<Answer<unknown>, { ok: false }>>()
  const paused = refusal?.code === 'sign_in_paused'

  // The pause is over by then, so a page left open does not keep its button disabled.
  useEffect(() => {
    if (!paused) return
    const timer = setTimeout(() => setRefusal(undefined), 15 * 60 * 1000)
    return () => clearTimeout(timer)
  }, [paused])

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setRefusal(undefined)
    const answer = await call((options) => signIn({ ...options, body: { email, password } }))
    // The API asks for a session's token only from someone who signed in meanwhile, in another tab.
    if (answer.ok || answer.code === 'wrong_csrf_token') {
      router.push(next)
      // Pages already loaded were a visitor's.
      router.refresh()
      return
    }
    setRefusal(answer)
    setBusy(false)
  }

  return (
    <form onSubmit={submit}>
      {refusal && (
        <Message kind="bad" icon={paused ? 'clock' : undefined}>
          {refusal.message}
        </Message>
      )}
      <TextField
        label="Email"
        type="email"
        autoComplete="email"
        required
        value={email}
        onChange={(event) => {
          setEmail(event.target.value)
          // The pause is for one email.
          if (paused) setRefusal(undefined)
        }}
      />
      <TextField
        label="Password"
        type="password"
        autoComplete="current-password"
        required
        value={password}
        onChange={(event) => setPassword(event.target.value)}
      />
      <div className={styles.actions}>
        <Button type="submit" kind="primary" wide busy={busy} disabled={paused}>
          Sign in
        </Button>
        <ButtonLink href="/forgot-password" wide>
          Forgot password?
        </ButtonLink>
      </div>
    </form>
  )
}
