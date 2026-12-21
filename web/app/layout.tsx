import type { Metadata } from 'next'
import localFont from 'next/font/local'
import { connection } from 'next/server'
import type { ReactNode } from 'react'
import { LiveProvider } from '@/components/live-provider/live-provider'
import { env } from '@/lib/env'
import '@/styles/tokens.css'
import '@/styles/global.css'

const geist = localFont({
  src: '../styles/fonts/geist-variable.woff2',
  variable: '--font-geist',
  weight: '100 900',
})

export const metadata: Metadata = {
  title: 'Lotline',
  description: 'Auctions that end fairly and that anyone can check.',
}

export default async function RootLayout({ children }: { children: ReactNode }) {
  // Every page renders for its own request: the settings and the script nonce belong to it.
  await connection()
  const { API_HOST, SENTRY_DSN_WEB, RELEASE_COMMIT } = env()
  return (
    <html
      lang="en"
      className={geist.variable}
      data-api-host={API_HOST}
      data-sentry-dsn={SENTRY_DSN_WEB}
      data-release-commit={RELEASE_COMMIT}
    >
      <body>
        <LiveProvider>{children}</LiveProvider>
      </body>
    </html>
  )
}
