'use client'

import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import { type FormEvent, useEffect, useId, useRef, useState } from 'react'
import { IconButton } from '@/components/button/icon-button'
import { firstView, readView, searchHint, type View, viewHref } from '@/components/catalog-controls/view'
import { Icon } from '@/components/icon/icon'
import styles from './search-box.module.css'

/**
 * The header's search. On the catalog a search keeps to the view being browsed and its filters;
 * elsewhere it opens the catalog's first view. From 741 pixels it is a box; below that, an icon
 * opens the box under the header. Pressing "/" outside a field puts the cursor in it (REQ-29 AC6).
 */
export function SearchBox() {
  const pathname = usePathname()
  const params = useSearchParams()
  const view = pathname === '/' ? readView(Object.fromEntries(params)) : firstView
  return <Box view={view} />
}

function Box({ view }: { view: View }) {
  const router = useRouter()
  const id = useId()
  const input = useRef<HTMLInputElement>(null)
  const [text, setText] = useState(view.search)
  // The search last sent from the box or shown from the address, and the address's search.
  const [sent, setSent] = useState(view.search)
  const [arrived, setArrived] = useState(view.search)
  // Open on a narrow screen while there is a search to show, so that it stays in sight.
  const [isOpen, setOpen] = useState(view.search !== '')
  // Counts the times the box was opened to be typed in, so each one puts the cursor in it.
  const [focusings, setFocusings] = useState(0)
  const { label, hint } = searchHint(view)

  // A search arriving in the address, after Back or Clear filters too, shows in the box. What was
  // typed since the last search was sent stays, though an earlier search arrives late (BUG-111).
  if (view.search !== arrived) {
    setArrived(view.search)
    setSent(view.search)
    if (text === sent) {
      setText(view.search)
      setOpen(view.search !== '')
    }
  }

  useEffect(() => {
    if (focusings > 0) input.current?.focus()
  }, [focusings])

  // One listener on the document. The key stays with a field, with a modifier key, and inside an
  // open dialog. It cannot be turned off yet: a known WCAG 2.1.4 departure (BUG-198).
  useEffect(() => {
    const press = (event: KeyboardEvent) => {
      if (event.key !== '/' || event.defaultPrevented) return
      if (event.ctrlKey || event.metaKey || event.altKey) return
      if (isField(event.target) || document.querySelector('dialog:modal')) return
      event.preventDefault()
      setOpen(true)
      setFocusings((count) => count + 1)
    }
    document.addEventListener('keydown', press)
    return () => document.removeEventListener('keydown', press)
  }, [])

  function toggle() {
    setOpen(!isOpen)
    if (!isOpen) setFocusings(focusings + 1)
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSent(text)
    router.push(viewHref({ ...view, search: text, page: 1 }))
  }

  return (
    <>
      <span className={styles.opener}>
        <IconButton icon="search" label="Search" aria-expanded={isOpen} aria-controls={id} onClick={toggle} />
      </span>
      {/* Sent by the browser itself before the page's script has started. */}
      <form
        id={id}
        role="search"
        action="/"
        className={styles.box}
        data-open={isOpen || undefined}
        onSubmit={submit}
      >
        <Icon name="search" />
        <input
          ref={input}
          type="search"
          name="q"
          className={styles.input}
          aria-label={label}
          placeholder={hint}
          enterKeyHint="search"
          value={text}
          onChange={(event) => setText(event.target.value)}
        />
        <kbd className={styles.key} aria-hidden="true">
          /
        </kbd>
      </form>
    </>
  )
}

/** Whether the key belongs to what has focus: a text field, a list or editable text. */
function isField(target: EventTarget | null) {
  if (!(target instanceof HTMLElement)) return false
  return target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)
}
