import { headers } from 'next/headers'
import { Suspense } from 'react'
import { ButtonLink } from '@/components/button/button'
import { Catalog, CatalogLoading } from '@/components/catalog/catalog'
import { Message } from '@/components/message/message'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import styles from './page.module.css'

interface Props {
  searchParams: Promise<{ email?: string | string[]; page?: string | string[] }>
}

export default async function BrowsePage({ searchParams }: Props) {
  const { email, page: asked } = await searchParams
  // The API reads anything that is not a page number as the first page.
  const page = Number(asked ?? 1)
  // An emailed link leads here once it has confirmed an address.
  const isFromLink = email === 'confirmed'
  const cookie = (await headers()).get('cookie') ?? ''
  const session = isFromLink ? await getSession(env().API_INTERNAL_URL, cookie) : null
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
      <h1 className={styles.title}>Live auctions</h1>
      {/* Not a `loading` file, which would stand in for every public page. The key shows the
          placeholder again for another page of lots. */}
      <Suspense key={page} fallback={<CatalogLoading />}>
        <Catalog page={page} />
      </Suspense>
    </main>
  )
}
