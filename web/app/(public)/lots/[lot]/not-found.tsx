import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'

/** Shown for a number that no published lot has. */
export default function LotNotFound() {
  return (
    <main>
      <EmptyState icon="search" title="Lot not found" text="There is no lot with this number.">
        <ButtonLink kind="primary" href="/">
          See live auctions
        </ButtonLink>
      </EmptyState>
    </main>
  )
}
