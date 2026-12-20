'use client'

import { useCallback, useSyncExternalStore } from 'react'
import { formatTimeLeft } from '@/lib/format'
import styles from './countdown.module.css'
import { findServerClock, serverNow } from './server-clock'

interface Props {
  endsAt: string
  /** The server's time when it made the page, so that the browser's first drawing matches it. */
  now: number
  /** On a dark background in both settings, such as the featured banner. */
  onNight?: boolean
}

/** The time left by the server's clock, ticking every second and red below 15 minutes (REQ-5 AC4). */
export function Countdown({ endsAt, now, onNight = false }: Props) {
  const secondsFrom = (time: number) => Math.max(0, Math.floor((Date.parse(endsAt) - time) / 1000))
  // It looks four times a second, so no second is skipped, and draws only when one has passed.
  const everyMoment = useCallback(
    (look: () => void) => {
      findServerClock(now)
      const timer = setInterval(look, 250)
      return () => clearInterval(timer)
    },
    [now],
  )
  const seconds = useSyncExternalStore(
    everyMoment,
    () => secondsFrom(serverNow() ?? now),
    () => secondsFrom(now),
  )
  const hot = seconds < 15 * 60 && (onNight ? styles.hotOnNight : styles.hot)
  return (
    <time dateTime={endsAt} className={[styles.time, hot].filter(Boolean).join(' ')}>
      {formatTimeLeft(seconds)}
    </time>
  )
}
