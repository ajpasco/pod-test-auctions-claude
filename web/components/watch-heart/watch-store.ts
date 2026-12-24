'use client'

import { useEffect, useSyncExternalStore } from 'react'
import type { SessionOut } from '@/lib/api/generated/types.gen'
import { readSessionNow, setWatched } from '@/lib/api/watches'

/** Where on the page a heart is. Only the one last selected shows a failure. */
export type Place = 'card' | 'banner' | 'lot'

interface Watched {
  /** What every heart for the lot shows: the last thing asked. */
  shown: boolean
  /** What the API last said it holds. */
  saved: boolean
  isSending: boolean
  /** The heart selected last. */
  by: Place
  /** The heart whose change did not go through, until the next selection. */
  failedAt: Place | null
}

/**
 * Every heart on the page reads the same lot from here, so a change shows on its card, the banner
 * and the lot at once. Changes for one lot are sent one after another, and end as the last one
 * asked.
 */
const lots = new Map<string, Watched>()
/**
 * Who is signed in, as the page's header last said; null for a visitor. Signing in again does not
 * load the page afresh, so each lot's entry is kept under its account and one account never sees
 * another's.
 */
let owner: number | null | undefined
const keyOf = (auctionId: number) => `${owner ?? 'visitor'}:${auctionId}`
const listeners = new Set<() => void>()
/** The signed-in session, once read. A visitor's answer is not kept: they may sign in. */
let session: Promise<SessionOut | null | 'failed'> | null = null

function changed() {
  for (const listener of listeners) listener()
}

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/**
 * Tells the store who is signed in. The header renders it on every page, before the page's hearts,
 * so on a change of account they show the new account's own state.
 */
export function useAccount(accountId: number | null) {
  setOwner(accountId)
  // A heart that rendered before the change reads again.
  useEffect(changed, [accountId])
}

function setOwner(accountId: number | null) {
  if (typeof window === 'undefined' || owner === accountId) return
  owner = accountId
  // The last account's token is no good now.
  session = null
}

function signedIn() {
  session ??= readSessionNow().then((answer) => (answer.ok ? answer.data : 'failed'))
  const asked = session
  // Only a signed-in answer is kept.
  void asked.then((found) => {
    if ((found === null || found === 'failed') && session === asked) session = null
  })
  return asked
}

/** What the lot shows now, starting from what the server said. */
export function useWatched(auctionId: number, fromServer: boolean) {
  const read = () => lots.get(keyOf(auctionId)) ?? { shown: fromServer, failedAt: null }
  const shown = useSyncExternalStore(
    subscribe,
    () => read().shown,
    () => fromServer,
  )
  const failedAt = useSyncExternalStore(
    subscribe,
    () => read().failedAt,
    () => null,
  )
  return { isWatched: shown, failedAt }
}

/**
 * Turns the heart over and saves it. Answers `sign-in` for a visitor, whose heart stays as it was.
 */
export async function toggle(auctionId: number, fromServer: boolean, place: Place): Promise<'done' | 'sign-in'> {
  const found = await signedIn()
  if (found === null) return 'sign-in'
  // Kept under the account the page shows, even if another signs in while it is sent.
  const key = keyOf(auctionId)
  let lot = lots.get(key)
  if (!lot) {
    lot = { shown: fromServer, saved: fromServer, isSending: false, by: place, failedAt: null }
    lots.set(key, lot)
  }
  if (found === 'failed' || (owner !== undefined && found.account_id !== owner)) {
    // Not this page's account, or a visitor's page with a session: out of date, and not sent. The
    // session is read again next time, as it may have ended by then (BUG-155).
    session = null
    lots.set(key, { ...lot, failedAt: place })
    changed()
    return 'done'
  }
  lots.set(key, (lot = { ...lot, shown: !lot.shown, by: place, failedAt: null }))
  changed()
  if (!lot.isSending) await send(key, auctionId, found.csrf_token)
  return 'done'
}

/** Sends what the lot shows until the API holds it too. A failure puts the heart back. */
async function send(key: string, auctionId: number, csrfToken: string) {
  const update = (change: Partial<Watched>) => {
    lots.set(key, { ...lots.get(key)!, ...change })
    changed()
  }
  update({ isSending: true })
  let lot = lots.get(key)!
  while (lot.shown !== lot.saved) {
    const wanted = lot.shown
    const answer = await setWatched(auctionId, wanted, csrfToken)
    if (!answer.ok) {
      // The session may have ended or changed: read it again next time.
      session = null
      const now = lots.get(key)!
      update({ shown: now.saved, failedAt: now.by })
      break
    }
    update({ saved: wanted })
    lot = lots.get(key)!
  }
  update({ isSending: false })
}

/** Which of these lots are watched now, as each heart shows them. */
export function useStillWatched(given: { auction_id: number; is_watched: boolean }[]) {
  const read = () =>
    given
      .filter((lot) => lots.get(keyOf(lot.auction_id))?.shown ?? lot.is_watched)
      .map((lot) => lot.auction_id)
      .join(' ')
  const ids = useSyncExternalStore(subscribe, read, read)
  return new Set(ids.split(' ').filter(Boolean).map(Number))
}
