import type { KeyboardEvent } from 'react'

const controls =
  'a[href], button:not(:disabled), input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex="0"]'

/** A key handler that moves Tab from the last control in an element to its first, and back. */
export function holdFocus(event: KeyboardEvent<HTMLElement>) {
  if (event.key !== 'Tab' || event.defaultPrevented) return
  const all = [...event.currentTarget.querySelectorAll<HTMLElement>(controls)].filter((control) =>
    control.checkVisibility({ visibilityProperty: true }),
  )
  const [first, last] = [all[0], all[all.length - 1]]
  const [from, to] = event.shiftKey ? [first, last] : [last, first]
  if (first !== last && document.activeElement === from) {
    event.preventDefault()
    to.focus()
  }
}
