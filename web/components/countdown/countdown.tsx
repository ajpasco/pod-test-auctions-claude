'use client'

import { useSyncExternalStore } from 'react'
import { formatTimeLeft } from '@/lib/format'
import styles from './countdown.module.css'

interface Props {
  endsAt: string
  /** When the server made the page, so that the browser's first drawing matches it. */
  now: number
  /** On a dark background in both settings, such as the featured banner. */
  onNight?: boolean
}

// It looks four times a second, so no second is skipped, and draws only when one has passed.
function everyMoment(look: () => void) {
  const timer = setInterval(look, 250)
  return () => clearInterval(timer)
}

/** The time left, ticking every second and red below 15 minutes (REQ-5 AC4). */
export function Countdown({ endsAt, now, onNight = false }: Props) {
  const secondsFrom = (time: number) => Math.max(0, Math.floor((Date.parse(endsAt) - time) / 1000))
  const seconds = useSyncExternalStore(
    everyMoment,
    () => secondsFrom(Date.now()),
    () => secondsFrom(now),
  )
  const hot = seconds < 15 * 60 && (onNight ? styles.hotOnNight : styles.hot)
  return (
    <time dateTime={endsAt} className={[styles.time, hot].filter(Boolean).join(' ')}>
      {formatTimeLeft(seconds)}
    </time>
  )
}
