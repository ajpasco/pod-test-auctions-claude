'use client'

import { useSyncExternalStore } from 'react'
import { formatTime } from '@/lib/format'

const never = () => () => {}

/** A time in the reader's own time zone. The server does not know it, so it writes New York's. */
export function useLocalTime(time: string) {
  return useSyncExternalStore(
    never,
    () => formatTime(time),
    () => formatTime(time, 'America/New_York'),
  )
}

export function LocalTime({ time }: { time: string }) {
  const text = useLocalTime(time)
  return <time dateTime={time}>{text}</time>
}
