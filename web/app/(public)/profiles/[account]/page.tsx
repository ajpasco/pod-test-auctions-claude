import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound, redirect } from 'next/navigation'
import { Profile } from '@/components/profile/profile'
import { listingsPage } from '@/components/profile/listings-page'
import { RemoveRating } from '@/components/remove-rating/remove-rating'
import { getAdminRatings } from '@/lib/api/admin-ratings'
import { getProfile } from '@/lib/api/profiles'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Profile · Lotline' }

interface Props {
  params: Promise<{ account: string }>
  searchParams: Promise<{ page?: string | string[]; listings?: string | string[] }>
}

/**
 * An account's public profile, under the site header (REQ-15 AC1), with its listings 24 a page
 * (REQ-21 AC1). An admin who is not suspended also sees each rating's writer and can remove it
 * (D-24); the API sends writers to nobody else.
 */
export default async function ProfilePage({ params, searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const { account } = await params
  const asked = await searchParams
  // The API reads anything that is not a page number as the first page.
  const read = await getProfile(env().API_INTERNAL_URL, cookie, account, Number(asked.listings ?? 1))
  if (!read) notFound()
  const { profile, now, page, pages, total } = read
  // A page past the last, as from an old link after the list shrank, shows the last page.
  if (total > 0 && page > pages) redirect(listingsPage(`/profiles/${account}`, pages))
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  let ratings
  if (session?.is_admin && !session.is_suspended) {
    const found = await getAdminRatings(env().API_INTERNAL_URL, cookie, account, Number(asked.page ?? 1))
    ratings = (
      <RemoveRating found={found} path={`/profiles/${account}`} csrfToken={session.csrf_token} />
    )
  }
  return (
    <main>
      <Profile profile={profile} now={now} page={page} pages={pages} total={total} ratings={ratings} />
    </main>
  )
}
