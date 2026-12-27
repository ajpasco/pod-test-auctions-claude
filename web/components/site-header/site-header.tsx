import { headers } from 'next/headers'
import { ButtonLink } from '@/components/button/button'
import { NoticeBell } from '@/components/notice-bell/notice-bell'
import { SearchBox } from '@/components/search-box/search-box'
import { SiteMenu } from '@/components/site-menu/site-menu'
import { WatchAccount } from '@/components/watch-heart/watch-account'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import { features as allFeatures } from '@/lib/features'
import type { Feature } from '@/lib/features/feature'
import { menu } from '@/lib/features/menu'
import { Logo } from './logo'
import { NavLinks } from './nav-links'
import styles from './site-header.module.css'

/** A visitor's menu ends with the way in, as the header's button is (BUG-25). */
const signIn = { label: 'Sign in', href: '/sign-in' }

/**
 * The top of every page: the Lotline mark and name, the features that are ready, the search and who is signed
 * in.
 */
export async function SiteHeader({ features = allFeatures }: { features?: readonly Feature[] }) {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  const viewer = session && { accountId: session.account_id, isAdmin: session.is_admin }
  const main = menu(features, 'main', viewer)
  // The menu also holds the person's own entries, all in the order of the list.
  const all = features.flatMap((feature) =>
    feature.place === 'admin' ? [] : menu([feature], feature.place, viewer),
  )
  return (
    <header className={styles.header}>
      <WatchAccount accountId={session?.account_id ?? null} />
      <Logo />
      {main.length > 0 && (
        <nav className={styles.nav} aria-label="Main">
          <NavLinks items={main} />
        </nav>
      )}
      <SearchBox />
      <div className={styles.end}>
        {all.length > 0 && (
          <div className={styles.menu}>
            <SiteMenu items={session ? all : [...all, signIn]} csrfToken={session?.csrf_token} />
          </div>
        )}
        {session ? (
          <>
            <NoticeBell csrfToken={session.csrf_token} />
            <SiteMenu items={all} name={session.display_name} csrfToken={session.csrf_token} />
          </>
        ) : (
          <ButtonLink href="/sign-in">Sign in</ButtonLink>
        )}
      </div>
    </header>
  )
}
