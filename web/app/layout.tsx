import type { Metadata } from 'next'
import localFont from 'next/font/local'
import { headers } from 'next/headers'
import { connection } from 'next/server'
import type { ReactNode } from 'react'
import { LiveProvider } from '@/components/live-provider/live-provider'
import { OutbidNotices } from '@/components/outbid-notice/outbid-notice'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import '@/styles/tokens.css'
import '@/styles/global.css'

const geist = localFont({
  src: '../styles/fonts/geist-variable.woff2',
  variable: '--font-geist',
  weight: '100 900',
})

// Receipt codes and fingerprints, through the --mono token (REQ-10 AC6).
const geistMono = localFont({
  src: '../styles/fonts/geist-mono-variable.woff2',
  variable: '--font-geist-mono',
  weight: '100 900',
})

export const metadata: Metadata = {
  title: 'Lotline',
  description: 'Auctions that end fairly and that anyone can check.',
}

export default async function RootLayout({ children }: { children: ReactNode }) {
  // Every page renders for its own request: the settings and the script nonce belong to it.
  await connection()
  const { API_HOST, API_INTERNAL_URL, SENTRY_DSN_WEB, RELEASE_COMMIT } = env()
  const session = await signedIn(API_INTERNAL_URL)
  return (
    <html
      lang="en"
      className={`${geist.variable} ${geistMono.variable}`}
      data-api-host={API_HOST}
      data-sentry-dsn={SENTRY_DSN_WEB}
      data-release-commit={RELEASE_COMMIT}
    >
      <body>
        <LiveProvider csrfToken={session?.csrf_token ?? null}>
          <OutbidNotices />
          {children}
        </LiveProvider>
      </body>
    </html>
  )
}

/**
 * Who is signed in, so their live connection can say where they stand. A page whose API call fails
 * still renders, with the public updates only: the page itself shows what went wrong.
 */
async function signedIn(apiUrl: string) {
  const cookie = (await headers()).get('cookie') ?? ''
  if (!cookie.includes('lotline_session=')) return null
  try {
    return await getSession(apiUrl, cookie)
  } catch {
    return null
  }
}
