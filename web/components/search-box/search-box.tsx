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
 * opens the box under the header.
 */
export function SearchBox() {
  const pathname = usePathname()
  const params = useSearchParams()
  const view = pathname === '/' ? readView(Object.fromEntries(params)) : firstView
  // Made again for each search in the address, so that the box shows it after Back or Clear filters.
  return <Box key={view.search} view={view} />
}

function Box({ view }: { view: View }) {
  const router = useRouter()
  const id = useId()
  const input = useRef<HTMLInputElement>(null)
  // Open on a narrow screen while there is a search to show, so that it stays in sight.
  const [isOpen, setOpen] = useState(view.search !== '')
  const [isOpened, setOpened] = useState(false)
  const { label, hint } = searchHint(view)

  useEffect(() => {
    if (isOpened) input.current?.focus()
  }, [isOpened])

  function toggle() {
    setOpen(!isOpen)
    setOpened(!isOpen)
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const search = new FormData(event.currentTarget).get('q')
    router.push(viewHref({ ...view, search: typeof search === 'string' ? search : '', page: 1 }))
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
          defaultValue={view.search}
        />
      </form>
    </>
  )
}
