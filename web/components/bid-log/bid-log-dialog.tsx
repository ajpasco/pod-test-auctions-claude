'use client'

import { Dialog } from '@/components/dialog/dialog'
import type { Answer } from '@/lib/api/client'
import type { BidLogOut, LotOut } from '@/lib/api/generated/types.gen'
import { BidLog } from './bid-log'
import styles from './bid-log.module.css'

const statuses = {
  scheduled: 'Scheduled',
  live: 'Live',
  sold: 'Sold',
  unsold: 'Unsold',
  cancelled: 'Cancelled',
} satisfies Record<LotOut['status'], string>

interface Props {
  lot: LotOut
  /** The newest entries, when asked for before the dialog opened, so it opens with them. */
  newest?: Answer<BidLogOut>
  onClose: () => void
}

/** A lot's bid log in a dialog of its own, over the lot. */
export function BidLogDialog({ lot, newest, onClose }: Props) {
  return (
    <Dialog title="Bid log" onClose={onClose}>
      <p className={styles.about}>
        Lot {lot.lot_number} · {statuses[lot.status]} · newest first
      </p>
      {lot.status === 'sold' && (
        <p className={styles.about}>
          Each bid shows its revealed maximum, whether that matches its seal, and its receipt code.
        </p>
      )}
      <BidLog auctionId={lot.auction_id} lotNumber={lot.lot_number} newest={newest} />
    </Dialog>
  )
}
