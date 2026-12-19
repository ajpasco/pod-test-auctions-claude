import Link from 'next/link'
import styles from './site-header.module.css'

/** The Lotline name, and the signed-in person's own name when there is one. */
export function SiteHeader({ name }: { name?: string }) {
  return (
    <header className={styles.header}>
      <Link href="/" className={styles.logo}>
        Lotline
      </Link>
      {name && <span className={styles.name}>{name}</span>}
    </header>
  )
}
