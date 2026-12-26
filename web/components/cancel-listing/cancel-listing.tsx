'use client'

import { useRouter } from 'next/navigation'
import { useState } from 'react'
import { Button, ButtonLink } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import { cancelListing } from '@/lib/api/listings'
import styles from './cancel-listing.module.css'

interface Props {
  id: number
  title: string
  lotNumber: number | null
  /** The session's. */
  csrfToken: string
  /** The button's words: **Cancel** on My listings, **Cancel listing** on the edit page. */
  label?: string
  /** Where to go once it is cancelled. Without it, the page is read again. */
  doneHref?: string
}

/** **Cancel**, which asks first and then cancels the listing for good (REQ-2 AC7). */
export function CancelListing({
  id,
  title,
  lotNumber,
  csrfToken,
  label = 'Cancel',
  doneHref,
}: Props) {
  const router = useRouter()
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string>()
  const [refusal, setRefusal] = useState<string>()

  function close() {
    setAsking(false)
    setProblem(undefined)
  }

  async function confirm() {
    setBusy(true)
    setProblem(undefined)
    const answer = await cancelListing(id, csrfToken)
    setBusy(false)
    if (answer.ok) {
      close()
      // The list shows it as Cancelled, read again from the API.
      if (doneHref) router.push(doneHref)
      router.refresh()
    } else if (answer.code === 'listing_has_bid') {
      close()
      setRefusal(answer.message)
    } else {
      setProblem(answer.message)
    }
  }

  return (
    <>
      <Button kind="danger" onClick={() => setAsking(true)}>
        {label}
      </Button>
      {asking && (
        // No close button, as s-cancel draws it: Escape and Keep listing close it (BUG-272).
        <Dialog title="Cancel this listing?" closeButton={false} onClose={close}>
          <p>{title} will show as Cancelled. You can&apos;t reopen it.</p>
          {problem && <Message kind="bad">{problem}</Message>}
          <div className={styles.actions}>
            <Button kind="danger" busy={busy} onClick={confirm}>
              Cancel listing
            </Button>
            <Button onClick={close}>Keep listing</Button>
          </div>
        </Dialog>
      )}
      {refusal && (
        <Dialog
          title="Changes not saved"
          label="Listing can't be changed"
          onClose={() => {
            setRefusal(undefined)
            // The row loses its buttons, now that it has a bid.
            router.refresh()
          }}
        >
          <Message kind="bad" icon="lock">
            {refusal}
          </Message>
          <div className={styles.actions}>
            {/* A whole page load: the lot's own address shows it over the catalog. */}
            <ButtonLink
              kind="primary"
              href={`/lots/${lotNumber}`}
              onClick={(event) => {
                event.preventDefault()
                // eslint-disable-next-line @next/next/no-location-assign-relative-destination
                window.location.assign(`/lots/${lotNumber}`)
              }}
            >
              View lot
            </ButtonLink>
          </div>
        </Dialog>
      )}
    </>
  )
}
