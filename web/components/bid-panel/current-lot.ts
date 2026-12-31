'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { useLive } from '@/components/live-provider/live-provider'
import { readLotNow } from '@/lib/api/bids'
import type { LotOut } from '@/lib/api/generated/types.gen'

/**
 * The lot as the viewer may bid on it now. Its price, bid count, status and end are the live ones.
 * When the live connection says the status changed, the lot is read again for everyone, as the
 * live message does not say whether an admin removed it. When it says the price or bid count
 * changed, it is read again only while `hasForm` says the lot shows this viewer a bid form, so the
 * form's minimum, maximum and standing follow it (REQ-5 AC1, REQ-3 AC8) and pages with no form add
 * no reads at a busy close (REQ-16 AC5). A read with fewer bids than the lot already has is never
 * shown, so the price never goes back (REQ-21 AC4). `reload` reads it again at once and gives the
 * lot read, or null when the read failed.
 */
export function useCurrentLot(first: LotOut, hasForm: (lot: LotOut) => boolean) {
  const [read, setRead] = useState(first)
  // A page loaded again, as after a receipt, starts from what it gives.
  const [given, setGiven] = useState(first)
  if (given !== first) {
    setGiven(first)
    setRead(first)
  }
  const lot = useLive(read)
  // Only the latest read is shown: an earlier one can answer after it.
  const asked = useRef(0)
  const { lot_number: lotNumber } = lot
  const reload = useCallback(async () => {
    const ask = ++asked.current
    const now = await readLotNow(lotNumber)
    if (!now.ok) return null
    if (ask === asked.current) {
      setRead((before) => (now.data.bid_count < before.bid_count ? before : now.data))
    }
    return now.data
  }, [lotNumber])
  const { price_cents: price, bid_count: bids, status } = lot
  const bid = price !== read.price_cents || bids !== read.bid_count
  const moved = status !== read.status || (bid && hasForm(lot))
  useEffect(() => {
    if (moved) void reload()
  }, [moved, price, bids, status, reload])
  return { lot, reload }
}
