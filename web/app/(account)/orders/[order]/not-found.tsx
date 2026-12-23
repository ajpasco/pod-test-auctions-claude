import type { Metadata } from 'next'
import { ButtonLink } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { SiteHeader } from '@/components/site-header/site-header'

export const metadata: Metadata = { title: 'Order not found · Lotline' }

/** Shown for an order that is not this person's, the same as for one that does not exist. */
export default function OrderNotFound() {
  return (
    <>
      <SiteHeader />
      <main>
        <EmptyState icon="search" title="Order not found" text="There's no such order in your account.">
          <ButtonLink kind="primary" href="/">
            See live auctions
          </ButtonLink>
        </EmptyState>
      </main>
    </>
  )
}
