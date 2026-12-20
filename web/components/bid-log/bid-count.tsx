'use client'

import { useState } from 'react'
import type { Answer } from '@/lib/api/client'
import { getLogPage } from '@/lib/api/bid-logs'
import type { BidLogOut, LotOut } from '@/lib/api/generated/types.gen'
import { BidLogDialog } from './bid-log-dialog'
import styles from './bid-log.module.css'

/** A lot's number of bids. Choosing it opens the bid log, once its newest entries are here. */
export function BidCount({ lot }: { lot: LotOut }) {
  const [busy, setBusy] = useState(false)
  const [newest, setNewest] = useState<Answer<BidLogOut>>()

  async function open() {
    if (busy) return
    setBusy(true)
    setNewest(await getLogPage(lot.auction_id))
    setBusy(false)
  }

  return (
    <>
      <button type="button" className={styles.bids} aria-busy={busy || undefined} onClick={open}>
        {lot.bid_count} {lot.bid_count === 1 ? 'bid' : 'bids'}
      </button>
      {newest && <BidLogDialog lot={lot} newest={newest} onClose={() => setNewest(undefined)} />}
    </>
  )
}
