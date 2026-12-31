'use client'

import { type KeyboardEvent, type PointerEvent, type ReactNode, useEffect, useRef } from 'react'
import { createPortal } from 'react-dom'
import { Dialog } from '@/components/dialog/dialog'
import { PhotoNav } from '@/components/lot-photos/photo-nav'
import styles from './photo-zoom.module.css'

/** How far one press of an arrow key moves the photo, in pixels. */
const STEP = 80
const arrows: Record<string, [left: number, top: number]> = {
  ArrowLeft: [-STEP, 0],
  ArrowRight: [STEP, 0],
  ArrowUp: [0, -STEP],
  ArrowDown: [0, STEP],
}

interface Props {
  title: string
  index: number
  count: number
  /** The current photo, enlarged. */
  photo: ReactNode
  onMove: (step: number) => void
  onClose: () => void
}

/** A lot's photo enlarged in its own dialog. Dragging or the arrow keys move around it. */
export function PhotoZoom({ title, index, count, photo, onMove, onClose }: Props) {
  const view = useRef<HTMLDivElement>(null)
  const pointer = useRef<{ x: number; y: number } | null>(null)

  // The arrow keys work as soon as it opens. The dialog has opened by now.
  useEffect(() => {
    view.current?.focus()
  }, [])

  // Each photo starts in the middle, and is centred again once its file loads, as its own shape
  // may differ from the 4:3 it held until then (BUG-146).
  useEffect(() => {
    const element = view.current
    if (!element) return
    const centre = () => {
      element.scrollLeft = (element.scrollWidth - element.clientWidth) / 2
      element.scrollTop = (element.scrollHeight - element.clientHeight) / 2
    }
    centre()
    const image = element.querySelector('img')
    image?.addEventListener('load', centre)
    return () => image?.removeEventListener('load', centre)
  }, [index])

  function press(event: KeyboardEvent) {
    const by = arrows[event.key]
    if (!by || !view.current) return
    event.preventDefault()
    view.current.scrollBy({ left: by[0], top: by[1], behavior: 'instant' })
  }

  function grab(event: PointerEvent<HTMLDivElement>) {
    if (event.button !== 0) return
    event.currentTarget.setPointerCapture(event.pointerId)
    pointer.current = { x: event.clientX, y: event.clientY }
  }

  // The photo moves with the pointer, so the view moves the other way.
  function drag(event: PointerEvent<HTMLDivElement>) {
    const from = pointer.current
    if (!from) return
    event.currentTarget.scrollBy({ left: from.x - event.clientX, top: from.y - event.clientY, behavior: 'instant' })
    pointer.current = { x: event.clientX, y: event.clientY }
  }

  const label = count > 1 ? `Photo ${index + 1} of ${count}, zoomed` : 'Photo, zoomed'
  // Outside the lot's dialog, so each dialog's controls are its own.
  return createPortal(
    <Dialog size="lot" title={title} label={label} onClose={onClose}>
      <h2 className={styles.title}>{title}</h2>
      <p className={styles.hint}>Drag the photo, or use the arrow keys, to look around.</p>
      {/* The keys work from the photo buttons too. */}
      <div className={styles.frame} onKeyDown={press}>
        <div
          ref={view}
          className={styles.view}
          role="region"
          aria-label="Enlarged photo"
          tabIndex={0}
          onPointerDown={grab}
          onPointerMove={drag}
          onPointerUp={() => (pointer.current = null)}
          onPointerCancel={() => (pointer.current = null)}
        >
          {photo}
        </div>
        <PhotoNav index={index} count={count} onMove={onMove} />
      </div>
    </Dialog>,
    document.body,
  )
}
