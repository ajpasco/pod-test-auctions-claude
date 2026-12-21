import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound, redirect } from 'next/navigation'
import { EditListing } from '@/components/listing-form/edit-listing'
import { EditListingFrame } from '@/components/listing-form/edit-listing-frame'
import { SiteHeader } from '@/components/site-header/site-header'
import { getListing } from '@/lib/api/listings'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Edit listing · Lotline' }

/** A seller's own published listing, to change until its first bid. Anyone else finds nothing. */
export default async function EditListingPage({
  params,
}: {
  params: Promise<{ listing: string }>
}) {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  if (!session) redirect('/sign-in')
  const listing = await getListing(env().API_INTERNAL_URL, cookie, (await params).listing)
  if (!listing) notFound()
  return (
    <>
      <SiteHeader />
      <main>
        <EditListingFrame>
          <EditListing listing={listing} csrfToken={session.csrf_token} />
        </EditListingFrame>
      </main>
    </>
  )
}
