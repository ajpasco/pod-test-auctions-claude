'use client'

import * as Sentry from '@sentry/nextjs'
import { usePathname } from 'next/navigation'
import { useEffect } from 'react'
import { Button } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { couldNotLoadAuctions, failed } from '@/lib/messages'

interface Props {
  error: Error & { digest?: string }
  /** Asks the server for the page again. */
  retry: () => void
}

/** Shown in place of a page that failed. The `error` files in `app/` use it. */
export function PageError({ error, retry }: Props) {
  const isCatalog = usePathname() === '/'
  useEffect(() => {
    Sentry.captureException(error)
  }, [error])
  return (
    <main>
      <EmptyState icon="warn" text={isCatalog ? couldNotLoadAuctions : failed}>
        <Button kind="primary" onClick={retry}>
          Try again
        </Button>
      </EmptyState>
    </main>
  )
}
