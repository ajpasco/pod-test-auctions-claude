'use client'

import { useAccount } from './watch-store'

/** Keeps every heart on the page to the account signed in now. Shows nothing. */
export function WatchAccount({ accountId }: { accountId: number | null }) {
  useAccount(accountId)
  return null
}
