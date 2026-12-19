import type { ComponentProps } from 'react'
import { Icon, type IconName } from '@/components/icon/icon'
import styles from './button.module.css'

/** A round button with only an icon. `label` is the name a screen reader says. */
export function IconButton({
  icon,
  label,
  ...button
}: { icon: IconName; label: string } & Omit<ComponentProps<'button'>, 'className' | 'children'>) {
  return (
    <button type="button" {...button} className={styles.icon} aria-label={label}>
      <Icon name={icon} />
    </button>
  )
}
