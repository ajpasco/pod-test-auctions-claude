import { type RefObject, useLayoutEffect } from 'react'

/**
 * Narrows each row of a lot's bid history or bid log while it sits level with its dialog's Close,
 * which stays in the corner over the scrolling content, so no row passes under it. The gap is
 * measured from where Close is, so it holds at every width. Rows that are not level keep the full
 * width the mockup draws (BUG-360, BUG-365). Checked as the dialog scrolls, as it or anything
 * around the rows changes size, and after every change to what the rows are drawn from (`rows`
 * and `shown`), not only to their count: a live bid puts a new row at the top and moves the others
 * down without changing any size. The attribute is set in the scroll event itself, and after a
 * change to the rows before the browser paints, so it applies in the same frame. Only the part
 * of a row its scrolling content shows counts: in a small dialog the content starts below Close,
 * so a row half hidden under the title stays full width.
 */
export function useClearOfClose(
  list: RefObject<HTMLOListElement | null>,
  rows: unknown,
  shown?: unknown,
) {
  useLayoutEffect(() => {
    const element = list.current
    const dialog = element?.closest('dialog')
    const close = dialog?.querySelector(':scope > * > button[aria-label="Close"]')
    if (!element || !dialog || !close) return
    let content: Element = element
    while (content !== dialog && !/auto|scroll/.test(getComputedStyle(content).overflowY)) {
      content = content.parentElement ?? dialog
    }
    const measure = () => {
      const button = close.getBoundingClientRect()
      const shown = content.getBoundingClientRect()
      // Close's focus ring reaches 6 pixels past the button.
      const gap = Math.max(0, element.getBoundingClientRect().right - button.left + 6)
      element.style.setProperty('--close-gap', `${gap}px`)
      const level = [...element.children].map((row) => {
        const box = row.getBoundingClientRect()
        const [top, bottom] = [Math.max(box.top, shown.top), Math.min(box.bottom, shown.bottom)]
        return top < button.bottom && bottom > button.top
      })
      level.forEach((under, index) => element.children[index].toggleAttribute('data-under-close', under))
    }
    measure()
    // Scrolling does not bubble, so the dialog listens as it goes down to the content.
    dialog.addEventListener('scroll', measure, { capture: true, passive: true })
    // Each box from the list up to the dialog, so a change in height above the rows counts too.
    const watcher = new ResizeObserver(measure)
    for (let box: Element | null = element; box && box !== dialog.parentElement; box = box.parentElement) {
      watcher.observe(box)
    }
    return () => {
      dialog.removeEventListener('scroll', measure, { capture: true })
      watcher.disconnect()
    }
  }, [list, rows, shown])
}
