'use client'

import { useRouter } from 'next/navigation'
import { type ComponentProps, type FormEvent, useState } from 'react'
import { Button } from '@/components/button/button'
import { TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { type Answer, call } from '@/lib/api/client'
import { signUp } from '@/lib/api/generated/sdk.gen'
import styles from './join-form.module.css'

const empty = { display_name: '', email: '', password: '', password_again: '' }

/** `token` is the one in the invite link. */
export function JoinForm({ token }: { token: string }) {
  const router = useRouter()
  const [typed, setTyped] = useState(empty)
  const [busy, setBusy] = useState(false)
  const [refusal, setRefusal] = useState<Extract<Answer<unknown>, { ok: false }>>()

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setRefusal(undefined)
    const answer = await call((options) => signUp({ ...options, body: { token, ...typed } }))
    // The API asks for a session's token only from someone who signed in meanwhile, in another tab.
    if (answer.ok || answer.code === 'wrong_csrf_token') {
      router.push(answer.ok ? '/check-email' : '/')
      // Pages already loaded were a visitor's.
      router.refresh()
      return
    }
    // The page checks the link again, and says that it was used or has expired.
    if (answer.code === 'invite_expired') {
      router.refresh()
      return
    }
    setRefusal(answer)
    setBusy(false)
  }

  function field(
    name: keyof typeof empty,
    input: Omit<ComponentProps<typeof TextField>, 'value' | 'onChange' | 'error'>,
  ) {
    return (
      <TextField
        {...input}
        error={refusal?.fields[name]}
        value={typed[name]}
        onChange={(event) => setTyped({ ...typed, [name]: event.target.value })}
      />
    )
  }

  const fieldErrors = !!refusal && Object.keys(empty).some((name) => name in refusal.fields)
  return (
    <>
      {/* It goes while the fields show errors, as the mockup's v-join-errors draws it (BUG-38). */}
      {!fieldErrors && (
        <p className={styles.invited}>You&apos;ve been invited to bid and sell on Lotline.</p>
      )}
      {/* The API's messages show beside the fields, not the browser's own. */}
      <form onSubmit={submit} noValidate>
        {refusal && !fieldErrors && <Message kind="bad">{refusal.message}</Message>}
        {field('display_name', {
          label: 'Display name',
          hint: '2 to 30 letters, numbers or spaces. Everyone can see it.',
          autoComplete: 'nickname',
          maxLength: 30,
        })}
        {field('email', { label: 'Email', type: 'email', autoComplete: 'email' })}
        {field('password', {
          label: 'Password',
          hint: 'At least 12 characters.',
          type: 'password',
          autoComplete: 'new-password',
        })}
        {field('password_again', {
          label: 'Password again',
          type: 'password',
          autoComplete: 'new-password',
        })}
        <div className={styles.actions}>
          <Button type="submit" kind="primary" wide busy={busy}>
            Create account
          </Button>
        </div>
      </form>
    </>
  )
}
