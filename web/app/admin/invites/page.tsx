import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound } from 'next/navigation'
import { InviteForm } from '@/components/invite-form/invite-form'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Invite a person · Lotline' }

export default async function AdminInvitesPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  // The layout does not run again when a link leads here from another admin page.
  if (!session?.is_admin) notFound()
  return (
    <main>
      <InviteForm csrfToken={session.csrf_token} />
    </main>
  )
}
