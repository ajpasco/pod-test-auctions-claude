'use client'

import { type ReactNode, type SyntheticEvent, useId, useLayoutEffect, useRef } from 'react'
import { IconButton } from '@/components/button/icon-button'
import styles from './dialog.module.css'
import { holdFocus } from './hold-focus'

interface Props {
  /** Its name, shown at the top. A lot's dialog shows its own heading instead. */
  title: string
  /** Its name for screen readers, when it says more than the title, as the mockup's labels do. */
  label?: string
  /** Shown just above the title, such as a receipt's standing. */
  above?: ReactNode
  /** Small is at most 472 pixels wide, a lot 970. */
  size?: 'small' | 'lot'
  /**
   * False opens it in place, as a panel hung from a control: no backdrop, Close button or held
   * focus, and Escape is for the caller to handle. It can change while open, keeping its fields.
   */
  modal?: boolean
  /** False leaves out the close (X) button, for a dialog whose own buttons close it, as drawn. */
  closeButton?: boolean
  id?: string
  /** Places and sizes it, for a panel opened in place. */
  className?: string
  /** Asked for with Escape or the close button. Stop rendering the dialog to close it. */
  onClose: () => void
  children: ReactNode
}

/** A dialog over the page, open for as long as it is rendered. Focus returns when it goes. */
export function Dialog({
  title,
  label,
  above,
  size = 'small',
  modal = true,
  closeButton = true,
  id,
  className,
  onClose,
  children,
}: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const content = useRef<HTMLDivElement>(null)
  const titleId = useId()
  const hasClose = modal && closeButton

  // A layout effect, because focus returns only if the dialog closes while still on the page.
  useLayoutEffect(() => {
    const element = dialog.current
    if (modal) element?.showModal()
    else {
      // In place, focus stays where it was, as on the control it hangs from.
      const from = document.activeElement
      element?.show()
      if (from instanceof HTMLElement) from.focus()
    }
    return () => element?.close()
  }, [modal])

  // A lot's Close is placed from its scrolling part's inner edge, so a classic scrollbar, which
  // narrows the photo, cannot push Close off it (BUG-286). Its width follows the scrollbar as it
  // comes and goes.
  useLayoutEffect(() => {
    const [element, scroller] = [dialog.current, content.current]
    if (size !== 'lot' || !element || !scroller) return
    const measure = () =>
      element.style.setProperty('--scrollbar', `${scroller.offsetWidth - scroller.clientWidth}px`)
    measure()
    const watcher = new ResizeObserver(measure)
    watcher.observe(scroller)
    return () => watcher.disconnect()
  }, [size])

  function cancel(event: SyntheticEvent) {
    // A file field inside the dialog sends this event too, when no file is chosen.
    if (event.target !== event.currentTarget) return
    event.preventDefault()
    onClose()
  }

  function closed({ currentTarget }: SyntheticEvent<HTMLDialogElement>) {
    // The browser closed it without asking, as a second Escape can.
    if (currentTarget.isConnected && !currentTarget.open) onClose()
  }

  return (
    <dialog
      ref={dialog}
      id={id}
      className={[styles.dialog, styles[size], hasClose ? undefined : styles.bare, className]
        .filter(Boolean)
        .join(' ')}
      aria-labelledby={label ? undefined : titleId}
      aria-label={label}
      onCancel={cancel}
      onClose={closed}
      onKeyDown={modal ? holdFocus : undefined}
    >
      {hasClose && (
        <div className={styles.close}>
          <IconButton icon="x" label="Close" onClick={onClose} />
        </div>
      )}
      {above && <div className={styles.above}>{above}</div>}
      <h2 id={titleId} className={styles.title} hidden={size === 'lot'}>
        {title}
      </h2>
      <div ref={content} className={styles.content}>
        {children}
      </div>
    </dialog>
  )
}
