'use client'

import * as Sentry from '@sentry/nextjs'
import { useEffect } from 'react'

/** Shown in place of a page that failed, inside the root layout. */
export default function PageError({ error }: { error: Error & { digest?: string } }) {
  useEffect(() => {
    Sentry.captureException(error)
  }, [error])
  return (
    <main>
      <h1>That didn&apos;t go through. Try again.</h1>
    </main>
  )
}
