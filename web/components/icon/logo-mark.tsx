import styles from './logo-mark.module.css'

/** The red slanted "L" before the Lotline name (REQ-29 AC1), drawn in docs/mockup.html. */
export function LogoMark() {
  return (
    <svg className={styles.mark} viewBox="0 0 34 28" aria-hidden="true">
      <path d="M8 0h7.5L10 19h17.5l-2.5 9H0z" />
      <path d="M20 0h7.5l-3.6 12.5h-7.5z" />
    </svg>
  )
}
