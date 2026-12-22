'use client'

import { useState } from 'react'
import { ButtonLink } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { Icon } from '@/components/icon/icon'
import { Message } from '@/components/message/message'
import { failed } from '@/lib/messages'
import styles from './watch-heart.module.css'
import { type Place, toggle, useWatched } from './watch-store'

interface Props {
  auctionId: number
  title: string
  /** What the server said when it made the page. */
  isWatched: boolean
  place: Place
}

/**
 * Watches a lot, or stops, without opening it. Every heart for the lot changes at once. A visitor
 * is asked to sign in, and a change that does not go through puts the heart back, and its
 * `WatchFailed` says so.
 */
export function WatchHeart({ auctionId, title, isWatched: fromServer, place }: Props) {
  const { isWatched } = useWatched(auctionId, fromServer)
  const [isAsking, setIsAsking] = useState(false)
  async function select() {
    if ((await toggle(auctionId, fromServer, place)) === 'sign-in') setIsAsking(true)
  }
  return (
    <span className={`${styles.place} ${styles[place] ?? ''}`}>
      <button
        type="button"
        className={styles.heart}
        aria-label={`${isWatched ? 'Stop watching' : 'Watch'} ${title}`}
        aria-pressed={isWatched}
        onClick={select}
      >
        <Icon name="heart" />
      </button>
      {isAsking && (
        <Dialog title="Sign in to watch" onClose={() => setIsAsking(false)}>
          <Message icon="lock">Sign in to bid or watch. Lotline is invite-only.</Message>
          <ButtonLink kind="primary" wide href="/sign-in">
            Sign in
          </ButtonLink>
        </Dialog>
      )}
    </span>
  )
}

/**
 * Says a heart's change did not go through. It lies in the page's flow, outside the photo, so at
 * every width and title length it wraps, is never cut off and covers nothing.
 */
export function WatchFailed({ auctionId, place }: { auctionId: number; place: Place }) {
  // Whether the lot is watched does not matter here.
  const { failedAt } = useWatched(auctionId, false)
  if (failedAt !== place) return null
  return (
    <p className={`${styles.failed} ${styles[`${place}Failed`] ?? ''}`} role="alert">
      {failed}
    </p>
  )
}
