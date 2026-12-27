'use client'

import Link from 'next/link'
import type { ComponentProps, MouseEvent } from 'react'
import styles from './button.module.css'

interface Look {
  /** Primary is the one main action of a screen. Danger is for what cannot be undone. */
  kind?: 'primary' | 'secondary' | 'danger'
  /** As wide as its container. */
  wide?: boolean
}

const look = ({ kind = 'secondary', wide }: Look) =>
  [styles.button, styles[kind], wide && styles.wide].filter(Boolean).join(' ')

/** While `busy`, it shows a spinner, keeps the focus and does nothing when chosen. */
export function Button({
  kind,
  wide,
  busy = false,
  type = 'button',
  onClick,
  children,
  ...button
}: Look & { busy?: boolean } & Omit<ComponentProps<'button'>, 'className'>) {
  // Stopping the click also stops the form from being sent.
  const choose = (event: MouseEvent<HTMLButtonElement>) =>
    busy ? event.preventDefault() : onClick?.(event)
  return (
    <button
      {...button}
      type={type}
      className={look({ kind, wide })}
      onClick={choose}
      aria-busy={busy || undefined}
      aria-disabled={busy || undefined}
    >
      {busy && <span className={styles.spinner} />}
      {children}
    </button>
  )
}

/** A link that looks like a button, for going to another page. */
export function ButtonLink({ kind, wide, ...link }: Look & Omit<ComponentProps<typeof Link>, 'className'>) {
  return <Link {...link} className={look({ kind, wide })} />
}

/**
 * A plain link that looks like a button. The page loads in full, so a dialog in the lot dialog's
 * slot does not stay open over the next page (BUG-249).
 */
export function ButtonAnchor({ kind, wide, ...link }: Look & Omit<ComponentProps<'a'>, 'className'>) {
  return <a {...link} className={look({ kind, wide })} />
}
