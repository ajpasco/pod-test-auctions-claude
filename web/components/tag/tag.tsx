import type { ReactNode } from 'react'
import { Icon, type IconName } from '@/components/icon/icon'
import styles from './tag.module.css'

interface Props {
  kind?: 'plain' | 'good' | 'warning' | 'bad'
  icon?: IconName
  /** The status in words, because colour alone never shows it. */
  children: ReactNode
}

/** A short label, such as a lot's status. */
export function Tag({ kind = 'plain', icon, children }: Props) {
  return (
    <span className={`${styles.tag} ${styles[kind]}`}>
      {icon && <Icon name={icon} />}
      {children}
    </span>
  )
}
