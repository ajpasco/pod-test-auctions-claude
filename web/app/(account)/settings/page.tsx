import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { DeleteAccount } from '@/components/delete-account/delete-account'
import { EmailSettingsForm } from '@/components/email-settings/email-settings-form'
import { signInFor } from '@/components/sign-in-form/return-to'
import { SiteHeader } from '@/components/site-header/site-header'
import { getEmailSettings } from '@/lib/api/email-settings'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Settings · Lotline' }

export default async function SettingsPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  // Emails link here, so a person can arrive signed out, and comes back after signing in (BUG-37).
  if (!session) redirect(signInFor('/settings'))
  const settings = await getEmailSettings(env().API_INTERNAL_URL, cookie)
  return (
    <>
      <SiteHeader />
      <main>
        <EmailSettingsForm settings={settings} csrfToken={session.csrf_token} />
        <DeleteAccount csrfToken={session.csrf_token} />
      </main>
    </>
  )
}
