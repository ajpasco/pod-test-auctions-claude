import { headers } from 'next/headers'
import { Suspense } from 'react'
import { ButtonLink } from '@/components/button/button'
import { Catalog, CatalogClear, CatalogHeading, CatalogLoading, CatalogTitle } from '@/components/catalog/catalog'
import { CatalogControls } from '@/components/catalog-controls/catalog-controls'
import { Featured, FeaturedSpace, showsFeatured } from '@/components/featured-banner/featured'
import { lotsQuery, readView, viewHref } from '@/components/catalog-controls/view'
import { Message } from '@/components/message/message'
import { getFeatured } from '@/lib/api/featured'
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
  // Without its lots the banner is left out, and the catalog shows all the same.
  const featured = showsFeatured(view) ? getFeatured(env().API_INTERNAL_URL, cookie).catch(() => null) : null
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
      {/* Its place is held while it loads, so the page below does not move when it comes (BUG-119). */}
      {featured && (
        <Suspense fallback={<FeaturedSpace />}>
          <Featured found={featured} />
        </Suspense>
      )}
      {/* Kept for every address, so that what is typed while one loads stays (BUG-111). The
          heading and Clear filters wait for the lots; the controls beside them do not. */}
      <CatalogControls
        view={view}
        heading={
          <Suspense key={`heading ${address}`} fallback={<CatalogTitle view={view} />}>
            <CatalogHeading view={view} found={found} />
          </Suspense>
        }
        after={
          <Suspense key={`clear ${address}`} fallback={null}>
            <CatalogClear view={view} found={found} />
          </Suspense>
        }
      />
      {/* Not a `loading` file, which would stand in for every public page. The key shows the
          placeholder again for another view or page of lots. */}
      <Suspense key={`cards ${address}`} fallback={<CatalogLoading />}>
        <Catalog view={view} found={found} />
      </Suspense>
    </main>
  )
}
