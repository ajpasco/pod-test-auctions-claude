import type { Metadata } from 'next'
import { headers } from 'next/headers'
import Link from 'next/link'
import { redirect } from 'next/navigation'
import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { JoinForm } from '@/components/join-form/join-form'
import { SiteHeader } from '@/components/site-header/site-header'
import { isInviteOpen } from '@/lib/api/invites'
import { getSession } from '@/lib/api/session'
import { appOrigin, env } from '@/lib/env'
// The two pages share one frame.
import frame from '../sign-in/page.module.css'
import styles from './page.module.css'

export const metadata: Metadata = { title: 'Join · Lotline' }

interface Props {
  searchParams: Promise<{ token?: string | string[] }>
}

export default async function JoinPage({ searchParams }: Props) {
  const { API_INTERNAL_URL } = env()
  const cookie = (await headers()).get('cookie') ?? ''
  if (await getSession(API_INTERNAL_URL, cookie)) redirect('/')

  const { token } = await searchParams
  if (typeof token !== 'string' || !(await isInviteOpen(API_INTERNAL_URL, appOrigin(), token))) {
    return (
      <>
        <SiteHeader />
        <main>
          <EmptyState
            icon="mail"
            title="This link won't work"
            text="This invite link has been used or has expired. Ask for a new one."
          >
            <ButtonLink href="/">Browse auctions</ButtonLink>
          </EmptyState>
        </main>
      </>
    )
  }
  return (
    <main className={frame.page}>
      <Link href="/" className={frame.logo}>
        Lotline
      </Link>
      <h1>Create your account</h1>
      <p className={styles.invited}>You&apos;ve been invited to bid and sell on Lotline.</p>
      <JoinForm token={token} />
    </main>
  )
}
