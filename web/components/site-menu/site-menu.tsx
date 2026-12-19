'use client'

import { type KeyboardEvent, useEffect, useId, useRef, useState } from 'react'
import { IconButton } from '@/components/button/icon-button'
import { holdFocus } from '@/components/dialog/hold-focus'
import { NavLinks } from '@/components/site-header/nav-links'
import type { MenuItem } from '@/lib/features/menu'
import styles from './site-menu.module.css'

/** The menu button and, under the header, the links it opens. The header itself stays (BUG-3). */
export function SiteMenu({ items }: { items: MenuItem[] }) {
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

  return (
    <div ref={frame} onKeyDown={press}>
      <IconButton
        ref={button}
        icon="menu"
        label="Menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        onClick={() => setOpen(!open)}
      />
      {open && (
        <nav id={menuId} className={styles.menu} aria-label="Menu">
          <NavLinks items={items} onChoose={() => setOpen(false)} />
        </nav>
      )}
    </div>
  )
}
