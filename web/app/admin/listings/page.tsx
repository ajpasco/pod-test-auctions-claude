import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound } from 'next/navigation'
import { AdminListings } from '@/components/admin-listings/admin-listings'
import { getAdminListings } from '@/lib/api/admin-listings'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Listings · Lotline' }

interface Props {
  searchParams: Promise<{ search?: string | string[]; page?: string | string[] }>
}

export default async function AdminListingsPage({ searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  // The layout does not run again when a link leads here from another admin page.
  if (!session?.is_admin) notFound()
  const params = await searchParams
  const search = typeof params.search === 'string' ? params.search.slice(0, 200) : ''
  // The API reads anything that is not a page number as the first page.
  const page = Number(params.page ?? 1)
  const found = await getAdminListings(env().API_INTERNAL_URL, cookie, search, page)
  return (
    <main>
      {/* Made again for each search, so the box and any message start afresh. */}
      <AdminListings key={search} found={found} search={search} csrfToken={session.csrf_token} />
    </main>
  )
}
