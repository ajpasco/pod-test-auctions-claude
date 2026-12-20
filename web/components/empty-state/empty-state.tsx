import type { ReactNode } from 'react'
import { Icon, type IconName } from '@/components/icon/icon'
import styles from './empty-state.module.css'

interface Props {
  icon: IconName
  /** The page's heading, when this is the whole page. */
  title?: string
  text: string
  children?: ReactNode
}

/** Stands where a list or page has nothing to show. Its children are the ways on. */
export function EmptyState({ icon, title, text, children }: Props) {
  return (
    <div className={styles.empty}>
      <Icon name={icon} />
      {title && <h1>{title}</h1>}
      <p>{text}</p>
      {children && <div className={styles.actions}>{children}</div>}
    </div>
  )
}
