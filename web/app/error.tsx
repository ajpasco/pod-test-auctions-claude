'use client'

import * as Sentry from '@sentry/nextjs'
import { useEffect } from 'react'
import { Button } from '@/components/button/button'
import { EmptyState } from '@/components/empty-state/empty-state'
import { failed } from '@/lib/messages'

interface Props {
  error: Error & { digest?: string }
  /** Asks the server for the page again. */
  retry: () => void
}

/** Shown in place of a page that failed, inside the root layout. */
export default function PageError({ error, retry }: Props) {
  useEffect(() => {
    Sentry.captureException(error)
  }, [error])
  return (
    <main>
      <EmptyState icon="warn" text={failed}>
        <Button kind="primary" onClick={retry}>
          Try again
        </Button>
      </EmptyState>
    </main>
  )
}
