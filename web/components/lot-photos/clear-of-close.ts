import { type RefObject, useLayoutEffect } from 'react'

/**
 * Keeps the row of photo buttons out of the column of its dialog's Close while its buttons are
 * level with it. On a phone Close stays in the lot's top corner while the content scrolls, so the
 * photo, and Zoom at its foot, pass under it (BUG-393). The row then ends left of Close and its
 * 6 pixel focus ring, and is whole again once it has passed, as the bid history's rows do
 * (BUG-360). Only the part of the row its scrolling content shows counts. Checked as the dialog
 * scrolls and as anything from the row up to the dialog changes size; set in the scroll event
 * itself, so it applies in the same frame.
 */
export function useClearOfClose(row: RefObject<HTMLElement | null>) {
  useLayoutEffect(() => {
    const element = row.current
    const dialog = element?.closest('dialog')
    const close = dialog?.querySelector(':scope > * > button[aria-label="Close"]')
    if (!element || !dialog || !close) return
    let content: Element = element
    while (content !== dialog && !/auto|scroll/.test(getComputedStyle(content).overflowY)) {
      content = content.parentElement ?? dialog
    }
    const measure = () => {
      // Where its buttons are with no room kept, as the row may centre them.
      const kept = element.style.getPropertyValue('margin-right')
      keep(element, '')
      const boxes = [...element.children].map((child) => child.getBoundingClientRect())
      keep(element, kept)
      if (boxes.length === 0) return
      const button = close.getBoundingClientRect()
      const shown = content.getBoundingClientRect()
      const end = Math.max(...boxes.map((box) => box.right))
      const [top, bottom] = [
        Math.max(shown.top, Math.min(...boxes.map((box) => box.top))),
        Math.min(shown.bottom, Math.max(...boxes.map((box) => box.bottom))),
      ]
      const isLevel = top < bottom && top < button.bottom && bottom > button.top
      const room = isLevel ? Math.max(0, end - button.left + 6) : 0
      keep(element, room > 0 ? `${room}px` : '')
    }
    measure()
    // Scrolling does not bubble, so the dialog listens as it goes down to the content.
    dialog.addEventListener('scroll', measure, { capture: true, passive: true })
    const watcher = new ResizeObserver(measure)
    for (let box: Element | null = element; box && box !== dialog.parentElement; box = box.parentElement) {
      watcher.observe(box)
    }
    return () => {
      dialog.removeEventListener('scroll', measure, { capture: true })
      watcher.disconnect()
      keep(element, '')
    }
  }, [row])
}

/** Sets the room the row keeps at its right, or none. */
function keep(element: HTMLElement, room: string) {
  if (room) element.style.setProperty('margin-right', room)
  else element.style.removeProperty('margin-right')
}
