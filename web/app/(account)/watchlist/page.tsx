import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { SiteHeader } from '@/components/site-header/site-header'
import { WatchedLots } from '@/components/watch-heart/watched-lots'
import { getWatches } from '@/lib/api/watches'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Watchlist · Lotline' }

export default async function WatchlistPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  const watches = await getWatches(env().API_INTERNAL_URL, cookie)
  if (!watches) redirect('/sign-in')
  return (
    <>
      <SiteHeader />
      <main>
        <WatchedLots watches={watches} />
      </main>
    </>
  )
}
