import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { ReceiptCheck } from '@/components/receipt-check/receipt-check'
import { getSavedReceipts } from '@/lib/api/receipts'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Verify a bid · Lotline' }

interface Props {
  searchParams: Promise<{ code?: string | string[] }>
}

/** Verify a bid: anyone enters a receipt code, and a signed-in bidder can pick a saved receipt. A
 * receipt's **Check receipt** opens it with `?code=`, which is checked at once (REQ-10 AC6). */
export default async function VerifyPage({ searchParams }: Props) {
  const { code } = await searchParams
  const cookie = (await headers()).get('cookie') ?? ''
  const saved = await getSavedReceipts(env().API_INTERNAL_URL, cookie)
  return (
    <main>
      <ReceiptCheck saved={saved ?? []} given={typeof code === 'string' ? code : undefined} />
    </main>
  )
}
