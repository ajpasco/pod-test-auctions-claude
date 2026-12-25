'use client'

import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import { type Fault, failedAt } from '@/components/verify-result/faults'
import type { Answer } from '@/lib/api/client'
import type { BidLogOut, LotOut } from '@/lib/api/generated/types.gen'
import type { SavedLog } from '@/lib/verify/types'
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
  lot: Pick<LotOut, 'auction_id' | 'lot_number' | 'status'>
  /** The newest entries, when asked for before the dialog opened, so it opens with them. */
  newest?: Answer<BidLogOut>
  /** A failed check's faults: the log says where it failed and marks those entries. */
  failure?: Fault[]
  /** The saved log a check read, shown in place of the API's pages (BUG-181). */
  file?: SavedLog
  onClose: () => void
}

/** A lot's bid log in a dialog of its own, over the lot. */
export function BidLogDialog({ lot, newest, failure, file, onClose }: Props) {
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
      {failure && (
        <div className={styles.alert}>
          <Message kind="bad">{failedAt(failure)}</Message>
        </div>
      )}
      <BidLog
        auctionId={lot.auction_id}
        lotNumber={lot.lot_number}
        newest={newest}
        file={file}
        marks={failure && new Map(failure.map((fault) => [fault.seq, fault.why]))}
      />
    </Dialog>
  )
}
