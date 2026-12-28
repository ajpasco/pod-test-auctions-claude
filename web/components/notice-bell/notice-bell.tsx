'use client'

import Link from 'next/link'
import { type KeyboardEvent, useCallback, useEffect, useId, useRef, useState } from 'react'
import { holdFocus } from '@/components/dialog/hold-focus'
import { Icon, type IconName } from '@/components/icon/icon'
import { useNoticesHeard } from '@/components/live-provider/live-provider'
import type { NoticeOut } from '@/lib/api/generated/types.gen'
import { markSeen, readNoticesNow } from '@/lib/api/notices'
import { formatTime } from '@/lib/format'
import styles from './notice-bell.module.css'

// The list is read again this often, when the tab regains focus, and at once when the live
// connection says a notice was written or is back after a drop (REQ-23 AC9).
const EVERY = 60_000

/** Each kind's icon, as docs/mockup.html #b-notices draws them. The words say what happened. */
const looks: Record<string, { icon: IconName; tone?: string }> = {
  outbid: { icon: 'warn', tone: styles.out },
  ending_soon: { icon: 'clock' },
  won: { icon: 'check', tone: styles.ok },
  lost: { icon: 'x' },
  sold: { icon: 'check', tone: styles.ok },
  unsold: { icon: 'x' },
  order_unpaid: { icon: 'warn', tone: styles.out },
  payment_received: { icon: 'check', tone: styles.ok },
  listing_removed: { icon: 'lock' },
}

/** The bell in the header, its red dot and the panel of the person's notices (REQ-23). */
export function NoticeBell({ csrfToken }: { csrfToken: string }) {
  const [open, setOpen] = useState(false)
  const [notices, setNotices] = useState<NoticeOut[]>([])
  const [hasNew, setHasNew] = useState(false)
  const frame = useRef<HTMLDivElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  const panelId = useId()

  const load = useCallback(async () => {
    const answer = await readNoticesNow()
    if (!answer.ok) return null
    setNotices(answer.data.notices)
    setHasNew(answer.data.has_new)
    return answer.data
  }, [])

  useEffect(() => {
    // The first read waits a turn, so the page's own work comes first.
    const first = setTimeout(load, 0)
    const again = setInterval(load, EVERY)
    const shown = () => {
      if (document.visibilityState === 'visible') load()
    }
    document.addEventListener('visibilitychange', shown)
    window.addEventListener('focus', load)
    return () => {
      clearTimeout(first)
      clearInterval(again)
      document.removeEventListener('visibilitychange', shown)
      window.removeEventListener('focus', load)
    }
  }, [load])

  useNoticesHeard(load)

  useEffect(() => {
    if (!open) return
    const closeOutside = ({ target }: PointerEvent) => {
      if (!frame.current?.contains(target as Node)) setOpen(false)
    }
    document.addEventListener('pointerdown', closeOutside)
    return () => document.removeEventListener('pointerdown', closeOutside)
  }, [open])

  async function show() {
    setOpen(true)
    const read = await load()
    const newest = read?.notices[0]
    // Only what the panel shows is marked. A notice written since has a higher ID and stays new.
    if (newest && (await markSeen(newest.id, csrfToken)).ok) setHasNew(false)
  }

  function press(event: KeyboardEvent<HTMLDivElement>) {
    if (!open) return
    holdFocus(event)
    if (event.key === 'Escape') {
      setOpen(false)
      button.current?.focus()
    }
  }

  return (
    <div ref={frame} className={styles.frame} onKeyDown={press}>
      <button
        ref={button}
        type="button"
        className={styles.bell}
        aria-label={hasNew ? 'Notifications, new' : 'Notifications'}
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        onClick={() => (open ? setOpen(false) : show())}
      >
        <Icon name="bell" />
        {hasNew && <span className={styles.dot} data-dot="" />}
      </button>
      {open && (
        <div id={panelId} className={styles.panel} role="dialog" aria-label="Notifications">
          <h2 className={styles.heading}>Notifications</h2>
          {notices.length === 0 ? (
            <p className={styles.none}>No notices yet.</p>
          ) : (
            notices.map((notice) => {
              const look = looks[notice.kind] ?? { icon: 'warn' }
              return (
                <Link
                  key={notice.id}
                  href={`/lots/${notice.lot_number}`}
                  className={styles.notice}
                  onClick={() => setOpen(false)}
                >
                  <span className={look.tone}>
                    <Icon name={look.icon} />
                  </span>
                  <span>{notice.text}</span>
                  <time dateTime={notice.at}>{formatTime(notice.at)}</time>
                </Link>
              )
            })
          )}
        </div>
      )}
    </div>
  )
}
