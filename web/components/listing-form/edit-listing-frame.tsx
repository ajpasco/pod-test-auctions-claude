import type { ReactNode } from 'react'
import styles from './edit-listing.module.css'

/** The edit page's column and heading. */
export function EditListingFrame({ children }: { children: ReactNode }) {
  return (
    <div className={styles.middle}>
      <h1>Edit listing</h1>
      {children}
    </div>
  )
}
