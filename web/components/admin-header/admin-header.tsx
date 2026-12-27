import { NoticeBell } from '@/components/notice-bell/notice-bell'
import { Logo } from '@/components/site-header/logo'
import { NavLinks } from '@/components/site-header/nav-links'
import styles from '@/components/site-header/site-header.module.css'
import { SiteMenu } from '@/components/site-menu/site-menu'
import type { SessionOut } from '@/lib/api/generated/types.gen'
import { features } from '@/lib/features'
import { menu } from '@/lib/features/menu'
import own from './admin-header.module.css'

/** The top of every admin page. It looks like the site's header and has the admin pages' links. */
export function AdminHeader({ session }: { session: SessionOut }) {
  const viewer = { accountId: session.account_id, isAdmin: session.is_admin }
  const links = menu(features, 'admin', viewer)
  const all = [...links, { label: 'Back to auctions', href: '/' }]
  return (
    <header className={styles.header}>
      <Logo className={own.logo}>Lotline admin</Logo>
      <nav className={styles.nav} aria-label="Admin">
        <NavLinks items={links} />
      </nav>
      <div className={`${styles.end} ${own.end}`}>
        <div className={styles.menu}>
          <SiteMenu items={all} csrfToken={session.csrf_token} />
        </div>
        {/* Just before the account button, as the admin header has no search (REQ-23 AC1). */}
        <NoticeBell csrfToken={session.csrf_token} />
        <SiteMenu items={all} name={session.display_name} csrfToken={session.csrf_token} />
      </div>
    </header>
  )
}
