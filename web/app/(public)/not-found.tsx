import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'

/** Shown by a public page with nothing to show, under the header it already has. */
export default function PublicNotFound() {
  return (
    <main>
      <h1>Page not found</h1>
      <EmptyState icon="search" text="There is nothing at this address.">
        <ButtonLink kind="primary" href="/">
          See live auctions
        </ButtonLink>
      </EmptyState>
    </main>
  )
}
