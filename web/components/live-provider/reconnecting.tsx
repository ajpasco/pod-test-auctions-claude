import { reconnecting } from '@/lib/live'
import styles from './reconnecting.module.css'

/** Says the live connection is down, as the mockup's b-reconnect draws it (REQ-5 AC2). */
export function Reconnecting() {
  return (
    <p className={styles.reconnecting} role="status">
      <span className={styles.spinner} aria-hidden="true" />
      {reconnecting}
    </p>
  )
}
