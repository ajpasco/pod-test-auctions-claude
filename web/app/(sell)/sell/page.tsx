import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { redirect } from 'next/navigation'
import { ConfirmEmailNotice } from '@/components/confirm-email/confirm-email-notice'
import { Message } from '@/components/message/message'
import { PhotoPicker } from '@/components/photo-picker/photo-picker'
import { SiteHeader } from '@/components/site-header/site-header'
import { startDraft } from '@/lib/api/listing-drafts'
import { getSession } from '@/lib/api/session'
import { appOrigin, env } from '@/lib/env'
import styles from './page.module.css'

export const metadata: Metadata = { title: 'Sell an item · Lotline' }

export default async function SellPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  if (!session) redirect('/sign-in')
  return (
    <>
      <SiteHeader />
      <main>
        <div className={styles.middle}>
          <h1>Sell an item</h1>
          {session.email_confirmed ? (
            <Draft cookie={cookie} csrfToken={session.csrf_token} />
          ) : (
            <ConfirmEmailNotice csrfToken={session.csrf_token} />
          )}
        </div>
      </main>
    </>
  )
}

async function Draft({ cookie, csrfToken }: { cookie: string; csrfToken: string }) {
  const apiUrl = env().API_INTERNAL_URL
  const started = await startDraft({ apiUrl, origin: appOrigin(), cookie, csrfToken })
  // A suspended account cannot sell.
  if ('refusal' in started) return <Message kind="bad">{started.refusal}</Message>
  const { id, photos } = started.draft
  return <PhotoPicker listingId={id} photos={photos} csrfToken={csrfToken} />
}
