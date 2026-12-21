import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'

/** Shown for an ID that no account has, or a deleted account's. */
export default function ProfileNotFound() {
  return (
    <main>
      <EmptyState icon="search" title="Account not found" text="There's no such account.">
        <ButtonLink kind="primary" href="/">
          See live auctions
        </ButtonLink>
      </EmptyState>
    </main>
  )
}
