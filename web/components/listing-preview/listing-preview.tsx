'use client'

import { useRouter } from 'next/navigation'
import { useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { IconButton } from '@/components/button/icon-button'
import { Dialog } from '@/components/dialog/dialog'
import { Icon } from '@/components/icon/icon'
import { useClearOfClose } from '@/components/lot-photos/clear-of-close'
import { ListingPublished } from '@/components/listing-published/listing-published'
import { Message } from '@/components/message/message'
import { Tag } from '@/components/tag/tag'
import type { DraftOut, PublishedOut } from '@/lib/api/generated/types.gen'
import { publishDraft } from '@/lib/api/listing-drafts'
import { formatPrice, formatTime } from '@/lib/format'
import styles from './listing-preview.module.css'

interface Props {
  /** A draft the API gave as a preview, so it has no gaps. */
  draft: DraftOut
  /** The session's. */
  csrfToken: string
  /** Goes back to the form. */
  onEdit: () => void
}

/** The lot as others will see it, and the button that publishes it. */
export function ListingPreview({ draft, csrfToken, onEdit }: Props) {
  const router = useRouter()
  const [shown, setShown] = useState(0)
  const [busy, setBusy] = useState(false)
  const [problem, setProblem] = useState<string>()
  const [published, setPublished] = useState<PublishedOut>()
  /** The seller asked to leave before the answer came. */
  const leaving = useRef(false)
  /** Previous and Next, kept clear of Close as the preview scrolls on a phone (BUG-393). */
  const arrows = useRef<HTMLDivElement>(null)
  useClearOfClose(arrows)
  const { title, photos, length_days: days, starts_at: start } = draft
  const move = (by: number) => setShown((shown + by + photos.length) % photos.length)

  async function publish() {
    setBusy(true)
    setProblem(undefined)
    const answer = await publishDraft(draft.id, csrfToken)
    setBusy(false)
    if (answer.ok) {
      setPublished(answer.data)
      // The Back button would otherwise return to the form of a draft that is gone.
      router.refresh()
    } else if (leaving.current) {
      onEdit()
    } else {
      setProblem(answer.message)
    }
  }

  function close() {
    // The listing may already be public, so the preview waits for the answer.
    if (busy) leaving.current = true
    else onEdit()
  }

  if (published) return <ListingPublished listing={published} onClose={() => router.push('/')} />
  return (
    <Dialog size="lot" title={`Preview of ${title}`} onClose={close}>
      <div className={styles.lot}>
        <div className={styles.photo}>
          <img src={photos[shown]?.copies?.large_url} alt={`Photo ${shown + 1} of ${title}`} />
          {photos.length > 1 && (
            <>
              <span className={styles.count}>
                {shown + 1} of {photos.length}
              </span>
              <div ref={arrows} className={styles.arrows}>
                <span>
                  <IconButton icon="left" label="Previous photo" onClick={() => move(-1)} />
                </span>
                <span>
                  <IconButton icon="right" label="Next photo" onClick={() => move(1)} />
                </span>
              </div>
            </>
          )}
        </div>
        <div className={styles.side}>
          <div className={styles.labels}>
            <Tag>Preview</Tag>
            <span>{draft.category}</span>
          </div>
          <h2 className={styles.title}>{title}</h2>
          <dl className={styles.terms}>
            <div>
              <dt>Starting price</dt>
              <dd>{formatPrice(draft.starting_price_cents ?? 0)}</dd>
            </div>
            <div>
              <dt>Length</dt>
              <dd>{days === 1 ? '1 day' : `${days} days`}</dd>
            </div>
          </dl>
          <p className={styles.start}>
            {start ? `Starts ${formatTime(start)}.` : 'Starts when you publish.'} You can edit or
            cancel until the first bid. Once it&apos;s live, the price and times are fixed.
          </p>
          {problem && <Message kind="bad">{problem}</Message>}
          <div className={styles.actions}>
            <Button kind="primary" busy={busy} onClick={publish}>
              Publish
            </Button>
            <Button disabled={busy} onClick={onEdit}>
              Edit
            </Button>
          </div>
        </div>
        <div className={styles.text}>
          <p className={styles.description}>{draft.description}</p>
          <p className={styles.location}>
            <Icon name="pin" />
            {draft.location}
          </p>
        </div>
      </div>
    </Dialog>
  )
}
