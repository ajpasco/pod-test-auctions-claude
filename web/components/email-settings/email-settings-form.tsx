'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, useState } from 'react'
import { Button } from '@/components/button/button'
import { Message } from '@/components/message/message'
import { call } from '@/lib/api/client'
import { saveEmailSettings } from '@/lib/api/generated/sdk.gen'
import type { EmailSettingsOut } from '@/lib/api/generated/types.gen'
import styles from './email-settings-form.module.css'

const emails: [kind: keyof EmailSettingsOut, label: string][] = [
  ['outbid', "I'm outbid"],
  ['ending_soon', 'A lot I follow ends within 1 hour'],
  ['lost', 'I lose an auction'],
  ['unsold', 'My item goes unsold'],
  ['payment_received', 'A payment is received'],
  ['order_unpaid', "A buyer doesn't pay"],
]

interface Props {
  settings: EmailSettingsOut
  /** The one of the person's session. */
  csrfToken: string
}

export function EmailSettingsForm({ settings, csrfToken }: Props) {
  const router = useRouter()
  const [choices, setChoices] = useState(settings)
  // The choices last saved. Any change makes new ones, even while saving, so "Saved" stays true.
  const [saved, setSaved] = useState<EmailSettingsOut>()
  const [problem, setProblem] = useState<string>()
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setSaved(undefined)
    setProblem(undefined)
    const answer = await call((options) =>
      saveEmailSettings({ ...options, headers: { 'X-CSRF-Token': csrfToken }, body: choices }),
    )
    if (answer.ok) {
      setSaved(choices)
      // The Back button would otherwise return to the page as it first loaded.
      router.refresh()
    } else {
      setProblem(answer.message)
    }
    setBusy(false)
  }

  return (
    <div className={styles.narrow}>
      <h1>Settings</h1>
      {/* Without autoComplete, Firefox puts back unsaved ticks after a reload. */}
      <form onSubmit={submit} autoComplete="off">
        <fieldset className={styles.choices}>
          <legend className={styles.legend}>Email me when</legend>
          {emails.map(([kind, label]) => (
            <label key={kind} className={styles.choice}>
              <input
                type="checkbox"
                className={styles.box}
                checked={choices[kind]}
                onChange={(event) => setChoices({ ...choices, [kind]: event.target.checked })}
              />
              {label}
            </label>
          ))}
        </fieldset>
        <p className={styles.hint}>
          We always email you when you win, sell, or a listing is removed.
        </p>
        <div className={styles.actions}>
          <Button type="submit" kind="primary" busy={busy}>
            Save
          </Button>
        </div>
      </form>
      {saved === choices && <Message kind="good">Saved</Message>}
      {problem && <Message kind="bad">{problem}</Message>}
    </div>
  )
}
