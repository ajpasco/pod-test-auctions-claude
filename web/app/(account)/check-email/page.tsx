import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { SendAgain } from '@/components/confirm-email/send-again'
import { EmptyState } from '@/components/empty-state/empty-state'
import { SiteHeader } from '@/components/site-header/site-header'
import { getConfirmationAddress } from '@/lib/api/email-confirmations'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Check your email · Lotline' }

export default async function CheckEmailPage() {
  const { API_INTERNAL_URL } = env()
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(API_INTERNAL_URL, cookie)
  if (!session) redirect('/sign-in')
  if (session.email_confirmed) redirect('/')
  const email = await getConfirmationAddress(API_INTERNAL_URL, cookie)
  return (
    <>
      <SiteHeader />
      <main>
        <EmptyState
          icon="mail"
          title="Check your email"
          fills
          text={`We sent a link to ${email}. Open it within 24 hours to confirm your email.`}
        >
          <SendAgain csrfToken={session.csrf_token} />
        </EmptyState>
      </main>
    </>
  )
}
