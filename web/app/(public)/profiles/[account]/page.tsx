import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound } from 'next/navigation'
import { Profile } from '@/components/profile/profile'
import { RemoveRating } from '@/components/remove-rating/remove-rating'
import { getAdminRatings } from '@/lib/api/admin-ratings'
import { getProfile } from '@/lib/api/profiles'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Profile · Lotline' }

interface Props {
  params: Promise<{ account: string }>
  searchParams: Promise<{ page?: string | string[] }>
}

/**
 * An account's public profile, under the site header (REQ-15 AC1). An admin who is not suspended
 * also sees each rating's writer and can remove it (D-24); the API sends writers to nobody else.
 */
export default async function ProfilePage({ params, searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const { account } = await params
  const profile = await getProfile(env().API_INTERNAL_URL, cookie, account)
  if (!profile) notFound()
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  let ratings
  if (session?.is_admin && !session.is_suspended) {
    // The API reads anything that is not a page number as the first page.
    const page = Number((await searchParams).page ?? 1)
    const found = await getAdminRatings(env().API_INTERNAL_URL, cookie, account, page)
    ratings = (
      <RemoveRating found={found} path={`/profiles/${account}`} csrfToken={session.csrf_token} />
    )
  }
  return (
    <main>
      <Profile profile={profile} ratings={ratings} />
    </main>
  )
}
