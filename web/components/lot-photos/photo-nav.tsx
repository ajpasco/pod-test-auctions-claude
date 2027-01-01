import { type ReactNode, useRef } from 'react'
import { IconButton } from '@/components/button/icon-button'
import { useClearOfClose } from './clear-of-close'
import styles from './lot-photos.module.css'

interface Props {
  index: number
  count: number
  /** Asked for with -1 or 1. */
  onMove: (step: number) => void
  /** More buttons, at the end of the row. */
  children?: ReactNode
}

/**
 * The row along a photo's foot: its place and the previous and next buttons, for several photos.
 * It keeps clear of its dialog's Close as the dialog scrolls (BUG-393).
 */
export function PhotoNav({ index, count, onMove, children }: Props) {
  const row = useRef<HTMLDivElement>(null)
  useClearOfClose(row)
  return (
    <div ref={row} className={styles.bar}>
      {count > 1 && (
        <>
          <span className={styles.place}>{`${index + 1} of ${count}`}</span>
          <span className={styles.round}>
            <IconButton icon="left" label="Previous photo" onClick={() => onMove(-1)} />
          </span>
          <span className={styles.round}>
            <IconButton icon="right" label="Next photo" onClick={() => onMove(1)} />
          </span>
        </>
      )}
      {children}
    </div>
  )
}
