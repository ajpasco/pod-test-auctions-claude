import type { Metadata } from 'next'
import { headers } from 'next/headers'
import Link from 'next/link'
import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { NewPasswordForm } from '@/components/password-reset/new-password-form'
import { SiteHeader } from '@/components/site-header/site-header'
import { isResetLinkOpen } from '@/lib/api/password-resets'
import { getSession } from '@/lib/api/session'
import { appOrigin, env } from '@/lib/env'
// The account pages share one frame.
import frame from '../sign-in/page.module.css'

export const metadata: Metadata = { title: 'Choose a new password · Lotline' }

interface Props {
  searchParams: Promise<{ token?: string | string[] }>
}

export default async function ResetPasswordPage({ searchParams }: Props) {
  const { API_INTERNAL_URL } = env()
  const { token } = await searchParams
  if (typeof token !== 'string' || !(await isResetLinkOpen(API_INTERNAL_URL, appOrigin(), token))) {
    return (
      <>
        <SiteHeader />
        <main>
          <EmptyState
            icon="clock"
            title="This link has expired"
            text="Reset links work once, for 1 hour."
          >
            <ButtonLink href="/forgot-password" kind="primary">
              Email me a new link
            </ButtonLink>
          </EmptyState>
        </main>
      </>
    )
  }
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(API_INTERNAL_URL, cookie)
  return (
    <main className={frame.page}>
      <Link href="/" className={frame.logo}>
        Lotline
      </Link>
      <h1>Choose a new password</h1>
      <NewPasswordForm token={token} csrfToken={session?.csrf_token} />
    </main>
  )
}
