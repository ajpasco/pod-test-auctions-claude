import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { MyListings } from '@/components/my-listings/my-listings'
import { SiteHeader } from '@/components/site-header/site-header'
import { getMyListings } from '@/lib/api/my-listings'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'My listings · Lotline' }

interface Props {
  searchParams: Promise<{ page?: string | string[] }>
}

export default async function MyListingsPage({ searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  if (!session) redirect('/sign-in')
  const asked = Number((await searchParams).page ?? 1)
  const { listings, now, page, pages } = await getMyListings(env().API_INTERNAL_URL, cookie, asked)
  return (
    <>
      <SiteHeader />
      <main>
        <MyListings listings={listings} now={now} page={page} pages={pages} csrfToken={session.csrf_token} />
      </main>
    </>
  )
}
