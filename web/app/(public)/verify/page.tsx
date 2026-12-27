import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { ClosedAuctions } from '@/components/closed-auctions/closed-auctions'
import { ReceiptCheck } from '@/components/receipt-check/receipt-check'
import { getClosedLots } from '@/lib/api/lots'
import { getSavedReceipts } from '@/lib/api/receipts'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Verify a bid · Lotline' }

interface Props {
  searchParams: Promise<{ code?: string | string[]; page?: string | string[] }>
}

/** Verify a bid: anyone enters a receipt code, and a signed-in bidder can pick a saved receipt. A
 * receipt's **Check receipt** opens it with `?code=`, which is checked at once (REQ-10 AC6). Below,
 * the closed auctions, 24 a page by `?page=` (REQ-25). */
export default async function VerifyPage({ searchParams }: Props) {
  const { code, page } = await searchParams
  const cookie = (await headers()).get('cookie') ?? ''
  const asked = Number(typeof page === 'string' ? page : 1)
  const [saved, closed] = await Promise.all([
    getSavedReceipts(env().API_INTERNAL_URL, cookie),
    // The API turns a page past the end into the last, and anything else into the first.
    getClosedLots(env().API_INTERNAL_URL, cookie, Number.isInteger(asked) && asked > 0 ? asked : 1),
  ])
  return (
    <main>
      <ReceiptCheck saved={saved ?? []} given={typeof code === 'string' ? code : undefined} />
      <ClosedAuctions found={closed} />
    </main>
  )
}
