import type { ReactNode } from 'react'
import { Icon, type IconName } from '@/components/icon/icon'
import styles from './message.module.css'

const kinds = {
  plain: { icon: undefined, role: undefined },
  good: { icon: 'check', role: 'status' },
  warning: { icon: 'warn', role: 'status' },
  bad: { icon: 'warn', role: 'alert' },
} as const

interface Props {
  kind?: keyof typeof kinds
  /** Instead of the kind's own icon. */
  icon?: IconName
  children: ReactNode
}

/** A notice in the page. A screen reader says it when it appears, unless it is plain. */
export function Message({ kind = 'plain', icon = kinds[kind].icon, children }: Props) {
  return (
    <div className={`${styles.message} ${styles[kind]}`} role={kinds[kind].role}>
      {icon && <Icon name={icon} />}
      <div className={styles.text}>{children}</div>
    </div>
  )
}
