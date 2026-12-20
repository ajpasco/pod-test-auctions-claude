import { headers } from 'next/headers'
import { Suspense } from 'react'
import { ButtonLink } from '@/components/button/button'
import { Catalog, CatalogHeading, CatalogLoading, CatalogTitle } from '@/components/catalog/catalog'
import { CatalogControls } from '@/components/catalog-controls/catalog-controls'
import { lotsQuery, readView, viewHref } from '@/components/catalog-controls/view'
import { Message } from '@/components/message/message'
import { getLots } from '@/lib/api/lots'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import styles from './page.module.css'

interface Props {
  searchParams: Promise<Record<string, string | string[] | undefined>>
}

export default async function BrowsePage({ searchParams }: Props) {
  const params = await searchParams
  // The address keeps the view, so that a reload, Back or the next page keeps the filters.
  const view = readView(params)
  const address = viewHref(view)
  // An emailed link leads here once it has confirmed an address.
  const isFromLink = params.email === 'confirmed'
  const cookie = (await headers()).get('cookie') ?? ''
  const session = isFromLink ? await getSession(env().API_INTERNAL_URL, cookie) : null
  // Asked once, for the heading and the cards, which each show what they have when it comes.
  const found = getLots(env().API_INTERNAL_URL, cookie, lotsQuery(view))
  // Its error is shown by the error page, through the components that wait for it.
  found.catch(() => {})
  return (
    <main>
      {/* The link can be for another account than the one signed in here. */}
      {isFromLink && session?.email_confirmed !== false && (
        <div className={styles.confirmed}>
          <Message kind="good">Your email is confirmed. You can bid and sell.</Message>
          {!session && (
            <ButtonLink kind="primary" href="/sign-in">
              Sign in
            </ButtonLink>
          )}
        </div>
      )}
      <Suspense key={`heading ${address}`} fallback={<CatalogTitle view={view} />}>
        <CatalogHeading view={view} found={found} />
      </Suspense>
      {/* Made again for each address, so that it shows what the address holds after Back. */}
      <CatalogControls key={`controls ${address}`} view={view} />
      {/* Not a `loading` file, which would stand in for every public page. The key shows the
          placeholder again for another view or page of lots. */}
      <Suspense key={`cards ${address}`} fallback={<CatalogLoading />}>
        <Catalog view={view} found={found} />
      </Suspense>
    </main>
  )
}
