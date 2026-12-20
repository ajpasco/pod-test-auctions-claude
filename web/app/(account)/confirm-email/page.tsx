import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { ConfirmLink } from '@/components/confirm-email/confirm-link'
import { SiteHeader } from '@/components/site-header/site-header'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Confirm your email · Lotline' }

interface Props {
  searchParams: Promise<{ token?: string | string[] }>
}

export default async function ConfirmEmailPage({ searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  const { token } = await searchParams
  return (
    <>
      <SiteHeader />
      <main>
        <ConfirmLink
          // The API takes up to 200 characters, and none of its tokens is as long. A missing or
          // longer one is answered as made up.
          token={typeof token === 'string' ? token.slice(0, 200) : ''}
          csrfToken={session?.csrf_token}
        />
      </main>
    </>
  )
}
