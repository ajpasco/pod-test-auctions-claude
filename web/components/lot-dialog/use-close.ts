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

const navigation = () => (typeof window === 'undefined' ? undefined : (window as { navigation?: Navigation }).navigation)

/**
 * Whether a page of this site comes before this one in this tab, for Back to return to. The
 * browser's own list says so where it has one: it holds only this site's pages, and none of those
 * ahead, as after Back (BUG-91). Elsewhere each entry of the tab carries its own answer (below).
 */
function cameFromThisSite() {
  const known = navigation()
  if (known) return known.canGoBack
  return behind() ?? (history.length > 1 && document.referrer.startsWith(`${location.origin}/`))
}

/** Where an entry of the tab keeps whether one of this site's pages is behind it. */
const BEHIND = 'lotlineBehind'

const behind = () => (history.state as Record<string, unknown> | null)?.[BEHIND] as boolean | undefined

/**
 * Without the Navigation API, `history.length` also counts the pages ahead, as after Back, so it
 * cannot say whether this entry has one behind it (BUG-91). Instead every entry records it as it is
 * written: an entry pushed on top of one of this site's has one behind it, and a replaced entry
 * keeps its own answer. The entry the page was opened at is behind nothing of this site unless the
 * page was reached from it, with an earlier entry in the tab; on loading, the pages ahead are gone,
 * so the length then counts only those behind. Back and Forward bring each entry's record back.
 */
function recordEntries() {
  if (typeof window === 'undefined' || navigation()) return
  const { pushState, replaceState } = history
  const opened = behind() ?? (history.length > 1 && document.referrer.startsWith(`${location.origin}/`))
  history.pushState = function (data: unknown, unused: string, url?: string | URL | null) {
    pushState.call(this, { ...(data as object), [BEHIND]: true }, unused, url)
  }
  history.replaceState = function (data: unknown, unused: string, url?: string | URL | null) {
    replaceState.call(this, { ...(data as object), [BEHIND]: behind() ?? opened }, unused, url)
  }
  history.replaceState(history.state, '')
}

recordEntries()
