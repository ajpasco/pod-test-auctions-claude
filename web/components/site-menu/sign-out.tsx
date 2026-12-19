'use client'

import { useState } from 'react'
import { Message } from '@/components/message/message'
import { call } from '@/lib/api/client'
import { signOut } from '@/lib/api/generated/sdk.gen'
import styles from './site-menu.module.css'

/** The menu's last entry. `csrfToken` is the one of the session it ends. */
export function SignOut({ csrfToken }: { csrfToken: string }) {
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string>()

  async function choose() {
    if (busy) return
    setBusy(true)
    setProblem(undefined)
    const answer = await call((options) =>
      signOut({ ...options, headers: { 'X-CSRF-Token': csrfToken } }),
    )
    // A session that has already ended is signed out too.
    if (answer.ok || answer.code === 'not_signed_in') {
      // A whole new page, so nothing of this person's is kept, such as what they typed.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign('/')
      return
    }
    setProblem(answer.message)
    setBusy(false)
  }

  return (
    <>
      <button type="button" className={styles.signOut} aria-busy={busy || undefined} onClick={choose}>
        Sign out
      </button>
      {problem && <Message kind="bad">{problem}</Message>}
    </>
  )
}
