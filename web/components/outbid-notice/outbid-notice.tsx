'use client'

import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { useEffect, useLayoutEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { Icon } from '@/components/icon/icon'
import { useOutbidNotices } from '@/components/live-provider/live-provider'
import styles from './outbid-notice.module.css'

/** The open modal dialog on top, if any. Everything outside it is inert, so notices go inside. */
function topDialog() {
  const open = [...document.querySelectorAll('dialog[open]')].filter((dialog) =>
    dialog.matches(':modal'),
  )
  return open.at(-1) ?? null
}

function useTopDialog() {
  const [dialog, setDialog] = useState<Element | null>(null)
  useEffect(() => {
    const look = () => setDialog(topDialog())
    look()
    const watching = new MutationObserver(look)
    watching.observe(document.body, { subtree: true, childList: true, attributeFilter: ['open'] })
    return () => watching.disconnect()
  }, [])
  return dialog
}

/**
 * Moves an open dialog down below the notices, so they sit above it as in the mockup (#b-outbid)
 * and cover none of it. `--notices` is where the dialog may start: 8 pixels below the last one.
 */
function useRoomAbove(dialog: Element | null, notices: HTMLElement | null) {
  useLayoutEffect(() => {
    if (!(dialog instanceof HTMLElement) || !notices) return
    const place = () => {
      const { bottom, height } = notices.getBoundingClientRect()
      dialog.style.setProperty('--notices', height > 0 ? `${Math.ceil(bottom) + 8}px` : '0px')
    }
    place()
    const watching = new ResizeObserver(place)
    watching.observe(notices)
    return () => {
      watching.disconnect()
      dialog.style.removeProperty('--notices')
    }
  }, [dialog, notices])
}

/**
 * A notice for each lot the signed-in person has just been outbid on, on whatever page they are
 * (REQ-5 AC5). Its live region is there from their first standing, before any notice can come,
 * so a screen reader says each new one.
 */
export function OutbidNotices() {
  const { notices, bidding, dismiss } = useOutbidNotices()
  const dialog = useTopDialog()
  const pathname = usePathname()
  const router = useRouter()
  // A state, not a ref: the region comes and goes, and moves into and out of dialogs.
  const [room, setRoom] = useState<HTMLDivElement | null>(null)
  useRoomAbove(dialog, room)

  if (!bidding && notices.length === 0) return null
  const region = (
    <section className={styles.notices} aria-label="Notices">
      <div ref={setRoom} role="status">
        {notices.length > 0 && (
          <ul className={styles.list}>
            {notices.map(({ lotNumber, title }) => {
              const href = `/lots/${lotNumber}`
              return (
                <li key={lotNumber} className={styles.notice}>
                  <Icon name="warn" />
                  <span className={styles.text}>You&apos;ve been outbid on the {title}.</span>
                  <Link
                    className={styles.view}
                    href={href}
                    onClick={() => {
                      dismiss(lotNumber)
                      // Already there: read the lot again, so the field offers the new amount.
                      if (pathname === href) router.refresh()
                    }}
                  >
                    View lot
                  </Link>
                  <button
                    type="button"
                    className={styles.close}
                    aria-label="Close"
                    onClick={() => dismiss(lotNumber)}
                  >
                    <Icon name="x" />
                  </button>
                </li>
              )
            })}
          </ul>
        )}
      </div>
    </section>
  )
  return dialog ? createPortal(region, dialog) : region
}
