import Link from 'next/link'
import type { ReactNode } from 'react'
import { LogoMark } from '@/components/icon/logo-mark'
import styles from './site-header.module.css'

/** The mark and the name, linking home. The mark is a decoration, so the link's name is the words. */
export function Logo({ children = 'Lotline' }: { children?: ReactNode }) {
  return (
    <Link href="/" className={styles.logo}>
      <LogoMark />
      {children}
    </Link>
  )
}
