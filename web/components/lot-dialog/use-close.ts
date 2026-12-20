'use client'

import { useRouter } from 'next/navigation'
import { useRef } from 'react'

/**
 * Closes a lot's dialog by going back to the page it was opened from. At a lot's own address there
 * may be no such page, and closing leads to `closeTo` instead. It happens once however often it is
 * asked: a second step back would leave the page behind too.
 */
export function useClose(closeTo?: string) {
  const router = useRouter()
  const isClosing = useRef(false)
  return () => {
    if (isClosing.current) return
    isClosing.current = true
    if (closeTo && !cameFromThisSite()) router.push(closeTo)
    else router.back()
  }
}

/** Whether a link of this site led here. In a tab of its own there is still nothing to go back to. */
const cameFromThisSite = () =>
  history.length > 1 && document.referrer.startsWith(`${location.origin}/`)
