import { Button, ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import type { AdminLogEntryOut, AdminLogOut } from '@/lib/api/generated/types.gen'
import styles from './admin-log.module.css'
import { LocalTime } from './local-time'

const inviteNotes = {
  waiting: 'Invite not used yet.',
  used: 'Invite used.',
  expired: 'Invite expired. The address has been erased.',
}

/** What was done, and to whom. */
function describe(entry: AdminLogEntryOut) {
  switch (entry.action) {
    case 'invite':
      return `Invited ${entry.invited_email ?? entry.account_name ?? 'someone'}`
    case 'remove_listing':
      return `Removed lot ${entry.lot_number}`
    case 'remove_rating':
      return `Removed a rating by ${entry.account_name}`
    case 'suspend':
      return `Suspended ${entry.account_name}`
    case 'restore':
      return `Restored ${entry.account_name}`
  }
}

/** One page of the admin log. Nothing on it changes an entry. */
export function AdminLog({ log }: { log: AdminLogOut }) {
  return (
    <div className={styles.log}>
      <h1>Admin log</h1>
      <p className={styles.muted}>Newest first. Entries can&apos;t be edited.</p>
      {log.entries.length === 0 ? (
        <EmptyState icon="clock" text="No admin actions yet." />
      ) : (
        <ul>
          {log.entries.map((entry) => (
            <li key={entry.id} className={styles.entry}>
              <div>
                <p className={styles.what}>{describe(entry)}</p>
                <p>{entry.invite_state ? inviteNotes[entry.invite_state] : entry.reason}</p>
              </div>
              <p className={styles.muted}>
                {entry.admin_name} · <LocalTime time={entry.created_at} />
              </p>
            </li>
          ))}
        </ul>
      )}
      {log.pages > 1 && (
        <nav className={styles.pages} aria-label="Pages">
          <PageLink page={log.page - 1} pages={log.pages}>
            Previous
          </PageLink>
          <span>
            Page {log.page} of {log.pages}
          </span>
          <PageLink page={log.page + 1} pages={log.pages}>
            Next
          </PageLink>
        </nav>
      )}
    </div>
  )
}

function PageLink({ page, pages, children }: { page: number; pages: number; children: string }) {
  if (page < 1 || page > pages) return <Button disabled>{children}</Button>
  return <ButtonLink href={`/admin/log?page=${page}`}>{children}</ButtonLink>
}
