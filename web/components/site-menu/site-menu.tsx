'use client'

import { type KeyboardEvent, useEffect, useId, useRef, useState } from 'react'
import { IconButton } from '@/components/button/icon-button'
import { holdFocus } from '@/components/dialog/hold-focus'
import { Icon } from '@/components/icon/icon'
import { NavLinks } from '@/components/site-header/nav-links'
import type { MenuItem } from '@/lib/features/menu'
import { SignOut } from './sign-out'
import styles from './site-menu.module.css'

interface Props {
  items: MenuItem[]
  /** With a name, the button is that person's initials and a down arrow instead of the menu icon. */
  name?: string
  /** The signed-in person's, to sign out with. */
  csrfToken?: string
}

/** The menu button and, under the header, the links it opens. The header itself stays (BUG-3). */
export function SiteMenu({ items, name, csrfToken }: Props) {
  const [open, setOpen] = useState(false)
  const frame = useRef<HTMLDivElement>(null)
  const button = useRef<HTMLButtonElement>(null)
  const menuId = useId()

  useEffect(() => {
    if (!open) return
    const closeOutside = ({ target }: PointerEvent) => {
      if (!frame.current?.contains(target as Node)) setOpen(false)
    }
    document.addEventListener('pointerdown', closeOutside)
    return () => document.removeEventListener('pointerdown', closeOutside)
  }, [open])

  function press(event: KeyboardEvent<HTMLDivElement>) {
    if (!open) return
    holdFocus(event)
    if (event.key === 'Escape') {
      setOpen(false)
      button.current?.focus()
    }
  }

  const opener = {
    ref: button,
    'aria-expanded': open,
    'aria-controls': open ? menuId : undefined,
    onClick: () => setOpen(!open),
  }

  return (
    <div ref={frame} onKeyDown={press}>
      {name ? (
        <button type="button" {...opener} className={styles.account}>
          <span className={styles.person} aria-hidden="true">
            {initials(name)}
          </span>
          <Icon name="chev" />
          <span className={styles.spoken}>Profile menu, {name}</span>
        </button>
      ) : (
        <IconButton {...opener} icon="menu" label="Menu" />
      )}
      {open && (
        <nav id={menuId} className={styles.menu} aria-label="Menu">
          <NavLinks items={items} onChoose={() => setOpen(false)} />
          {csrfToken && <SignOut csrfToken={csrfToken} />}
        </nav>
      )}
    </div>
  )
}

/** The first letters of the first and last words: PR for Priya Raman. */
function initials(name: string) {
  const words = name.split(' ')
  return [words[0], ...words.slice(1).slice(-1)].map((word) => [...word][0]?.toUpperCase()).join('')
}
