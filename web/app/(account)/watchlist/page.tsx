import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { SiteHeader } from '@/components/site-header/site-header'
import { WatchedLots } from '@/components/watch-heart/watched-lots'
import { getWatches } from '@/lib/api/watches'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Watchlist · Lotline' }

interface Props {
  searchParams: Promise<{ page?: string | string[] }>
}

export default async function WatchlistPage({ searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const watches = await getWatches(env().API_INTERNAL_URL, cookie, Number((await searchParams).page ?? 1))
  if (!watches) redirect('/sign-in')
  // A page past the last, as from an old link after the list shrank, shows the last page.
  if (watches.total > 0 && (watches.page ?? 1) > watches.pages) {
    redirect(watches.pages === 1 ? '/watchlist' : `/watchlist?page=${watches.pages}`)
  }
  return (
    <>
      <SiteHeader />
      <main>
        <WatchedLots watches={watches} />
      </main>
    </>
  )
}
