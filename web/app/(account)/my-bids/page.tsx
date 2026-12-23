import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { MyBids } from '@/components/my-bids/my-bids'
import { SiteHeader } from '@/components/site-header/site-header'
import { getMyBids } from '@/lib/api/my-bids'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'My bids · Lotline' }

export default async function MyBidsPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  const read = await getMyBids(env().API_INTERNAL_URL, cookie)
  if (!read) redirect('/sign-in')
  return (
    <>
      <SiteHeader />
      <main>
        <MyBids bids={read.bids} now={read.now} />
      </main>
    </>
  )
}
