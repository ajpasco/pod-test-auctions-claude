import type { ReactNode } from 'react'
import { Icon, type IconName } from '@/components/icon/icon'
import styles from './empty-state.module.css'

interface Props {
  icon: IconName
  /** The page's heading, when this is the whole page. */
  title?: string
  text: string
  /**
   * It is the whole page, as the mockup's `.page.empty`: on a phone the page's own 16 pixels are
   * all the space around it (BUG-47).
   */
  fills?: boolean
  children?: ReactNode
}

/** Stands where a list or page has nothing to show. Its children are the ways on. */
export function EmptyState({ icon, title, text, fills = false, children }: Props) {
  return (
    <div className={fills ? `${styles.empty} ${styles.fills}` : styles.empty}>
      <Icon name={icon} />
      {title && <h1>{title}</h1>}
      <p>{text}</p>
      {children && <div className={styles.actions}>{children}</div>}
    </div>
  )
}
