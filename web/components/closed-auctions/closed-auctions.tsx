'use client'

import { useState } from 'react'
import { LocalTime } from '@/components/admin-log/local-time'
import { useLive } from '@/components/live-provider/live-provider'
import { Message } from '@/components/message/message'
import { Pager } from '@/components/pager/pager'
import { VerifyChecks } from '@/components/verify-result/verify-result'
import type { LotCardOut, LotsOut } from '@/lib/api/generated/types.gen'
import { findLot } from '@/lib/api/lots'
import { formatPrice } from '@/lib/format'
import { couldNotLoadAuctions } from '@/lib/messages'
import styles from './closed-auctions.module.css'

interface Props {
  /** One page of sold and unsold lots, newest closed first. Null when they could not load. */
  found: LotsOut | null
}

/**
 * Under **Verify a bid**: the closed auctions, most recently closed first, 24 a page. Selecting one
 * runs its result's checks here, in this browser (REQ-25). Cancelled ones have no result to verify,
 * so the API leaves them out.
 */
export function ClosedAuctions({ found }: Props) {
  const [chosen, setChosen] = useState<LotCardOut>()
  if (found && found.total === 0) return null
  return (
    <section className={styles.closed} aria-labelledby="closed-auctions">
      <h2 id="closed-auctions" className={styles.heading}>
        Or check a closed auction
      </h2>
      <p className={styles.about}>Most recently closed first. Select one to run its checks.</p>
      {!found ? (
        <div className={styles.failed}>
          <Message kind="bad">{couldNotLoadAuctions}</Message>
        </div>
      ) : (
        <>
          <ul aria-label="Closed auctions" className={styles.list}>
            {found.lots.map((lot) => (
              <Row key={lot.lot_number} lot={lot} onSelect={() => setChosen(lot)} />
            ))}
          </ul>
          <Pager page={found.page ?? 1} pages={found.pages} href={(page) => `/verify?page=${page}`} />
        </>
      )}
      {chosen && (
        <VerifyChecks
          about={`${chosen.title} · Lot ${chosen.lot_number}`}
          load={() => findLot(chosen.lot_number)}
          onClose={() => setChosen(undefined)}
        />
      )}
    </section>
  )
}

/** A closed auction: its photo, title, number, final price or "Unsold", and when it closed. */
function Row({ lot: first, onSelect }: { lot: LotCardOut; onSelect: () => void }) {
  // A closed lot's price and status no longer change, but they are read as every list reads them
  // (rule 23).
  const lot = useLive(first)
  return (
    <li className={styles.row}>
      <img src={lot.photo.small_url} alt={`Photo of ${lot.title}`} />
      <div className={styles.what}>
        <h3>
          <button type="button" className={styles.select} onClick={onSelect}>
            {lot.title}
          </button>
        </h3>
        <p>
          Lot {lot.lot_number} · {lot.status === 'sold' ? formatPrice(lot.price_cents) : 'Unsold'}
          {lot.closed_at && (
            <>
              {' · closed '}
              <LocalTime time={lot.closed_at} />
            </>
          )}
        </p>
      </div>
    </li>
  )
}
