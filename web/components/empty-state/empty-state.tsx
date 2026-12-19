import type { ReactNode } from 'react'
import { Icon, type IconName } from '@/components/icon/icon'
import styles from './empty-state.module.css'

/** Stands where a list or page has nothing to show. Its children are the ways on. */
export function EmptyState({ icon, text, children }: { icon: IconName; text: string; children?: ReactNode }) {
  return (
    <div className={styles.empty}>
      <Icon name={icon} />
      <p>{text}</p>
      {children && <div className={styles.actions}>{children}</div>}
    </div>
  )
}
