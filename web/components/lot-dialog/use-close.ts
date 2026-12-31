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

/** The Navigation API, where the browser has it. */
interface Navigation {
  canGoBack: boolean
}

/**
 * Whether a page of this site comes before this one in this tab, for Back to return to. The
 * browser's own list says so where it has one: it holds only this site's pages, and none of those
 * ahead, as after Back (BUG-91). Elsewhere a link of this site must have led here, in a tab with
 * more than this page.
 */
function cameFromThisSite() {
  const navigation = (window as { navigation?: Navigation }).navigation
  if (navigation) return navigation.canGoBack
  return history.length > 1 && document.referrer.startsWith(`${location.origin}/`)
}
