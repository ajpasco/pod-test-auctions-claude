import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { MyBids } from '@/components/my-bids/my-bids'
import { SiteHeader } from '@/components/site-header/site-header'
import { getMyBids } from '@/lib/api/my-bids'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'My bids · Lotline' }

interface Props {
  searchParams: Promise<{ page?: string | string[] }>
}

export default async function MyBidsPage({ searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const read = await getMyBids(env().API_INTERNAL_URL, cookie, Number((await searchParams).page ?? 1))
  if (!read) redirect('/sign-in')
  // A page past the last, as from an old link after the list shrank, shows the last page.
  if (read.total > 0 && read.page > read.pages) {
    redirect(read.pages === 1 ? '/my-bids' : `/my-bids?page=${read.pages}`)
  }
  return (
    <>
      <SiteHeader />
      <main>
        <MyBids bids={read.bids} now={read.now} page={read.page} pages={read.pages} total={read.total} />
      </main>
    </>
  )
}
