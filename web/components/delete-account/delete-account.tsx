'use client'

import { type FormEvent, useEffect, useRef, useState } from 'react'
import { Button, ButtonLink } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { deleteAccount } from '@/lib/api/account'
import styles from './delete-account.module.css'

interface Props {
  /** The session's. */
  csrfToken: string
}

/** The last part of Settings: **Delete account**, which asks for the password first (REQ-15). */
export function DeleteAccount({ csrfToken }: Props) {
  const [asking, setAsking] = useState(false)
  const [password, setPassword] = useState('')
  const [wrong, setWrong] = useState<string>()
  const [problem, setProblem] = useState<string>()
  const [unsettled, setUnsettled] = useState<string>()
  const [busy, setBusy] = useState(false)
  const field = useRef<HTMLInputElement>(null)

  // After the dialog has opened, which puts the focus on its first button: the password is the
  // one thing to type.
  useEffect(() => {
    if (asking) field.current?.focus()
  }, [asking])

  function close() {
    setAsking(false)
    setPassword('')
    setWrong(undefined)
    setProblem(undefined)
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setWrong(undefined)
    setProblem(undefined)
    const answer = await deleteAccount(password, csrfToken)
    if (answer.ok || answer.code === 'not_signed_in') {
      // A whole new page, so nothing of this person's is kept.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign('/')
      return
    }
    setBusy(false)
    if (answer.code === 'wrong_password') {
      setWrong(answer.fields.password ?? answer.message)
    } else if (answer.code === 'account_unsettled') {
      close()
      setUnsettled(answer.message)
    } else {
      setProblem(answer.message)
    }
  }

  return (
    <section className={styles.section} aria-labelledby="delete-account">
      <h2 id="delete-account" className={styles.heading}>
        Delete account
      </h2>
      <p className={styles.sub}>Erases your name, email and password.</p>
      <div className={styles.actions}>
        <Button kind="danger" onClick={() => setAsking(true)}>
          Delete account
        </Button>
      </div>
      {asking && (
        <Dialog title="Delete your account?" onClose={close}>
          <p>
            Your name, email and password are erased, and listings without bids are cancelled.
            Bids stay in the public logs with nothing linking them to you. This can&apos;t be
            undone.
          </p>
          <form onSubmit={submit} className={styles.form}>
            <TextField
              label="Password"
              type="password"
              autoComplete="current-password"
              ref={field}
              required
              maxLength={1000}
              value={password}
              error={wrong}
              onChange={(event) => setPassword(event.target.value)}
            />
            {problem && <Message kind="bad">{problem}</Message>}
            <div className={styles.actions}>
              <Button type="submit" kind="danger" busy={busy}>
                Delete account
              </Button>
              <Button onClick={close}>Keep account</Button>
            </div>
          </form>
        </Dialog>
      )}
      {unsettled && (
        <Dialog
          title="You can't delete your account yet"
          onClose={() => setUnsettled(undefined)}
        >
          <Message kind="warning">{unsettled}</Message>
          <div className={styles.actions}>
            <ButtonLink kind="primary" href="/my-bids">
              See My bids
            </ButtonLink>
            <Button onClick={() => setUnsettled(undefined)}>Close</Button>
          </div>
        </Dialog>
      )}
    </section>
  )
}
