import { headers } from 'next/headers'
import { ButtonLink } from '@/components/button/button'
import { Message } from '@/components/message/message'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import styles from './page.module.css'

interface Props {
  searchParams: Promise<{ email?: string | string[] }>
}

export default async function StartPage({ searchParams }: Props) {
  // An emailed link leads here once it has confirmed an address.
  const isFromLink = (await searchParams).email === 'confirmed'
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
      <h1 className={styles.title}>Auctions that end fairly and that anyone can check.</h1>
    </main>
  )
}
