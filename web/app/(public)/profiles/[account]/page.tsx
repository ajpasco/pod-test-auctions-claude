import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { Profile } from '@/components/profile/profile'
import { getProfile } from '@/lib/api/profiles'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Profile · Lotline' }

/** An account's public profile, under the site header (REQ-15 AC1). */
export default async function ProfilePage({ params }: { params: Promise<{ account: string }> }) {
  const profile = await getProfile(env().API_INTERNAL_URL, (await params).account)
  if (!profile) notFound()
  return (
    <main>
      <Profile profile={profile} />
    </main>
  )
}
