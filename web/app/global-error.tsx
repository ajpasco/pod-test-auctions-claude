'use client'

import * as Sentry from '@sentry/nextjs'
import { useEffect } from 'react'
import '@/styles/tokens.css'
import '@/styles/global.css'

/** Shown when a page fails altogether. It replaces the root layout, so it has its own <html>. */
export default function GlobalError({ error }: { error: Error & { digest?: string } }) {
  useEffect(() => {
    Sentry.captureException(error)
  }, [error])
  return (
    <html lang="en">
      <body>
        <main>
          <title>Lotline</title>
          <h1>That didn&apos;t go through. Try again.</h1>
        </main>
      </body>
    </html>
  )
}
