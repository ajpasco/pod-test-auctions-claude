import type { Metadata } from 'next'
import { headers } from 'next/headers'
import Link from 'next/link'
import { ForgotPasswordForm } from '@/components/password-reset/forgot-password-form'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
// The account pages share one frame.
import frame from '../sign-in/page.module.css'

export const metadata: Metadata = { title: 'Reset your password · Lotline' }

export default async function ForgotPasswordPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  return (
    <main className={frame.page}>
      <Link href="/" className={frame.logo}>
        Lotline
      </Link>
      <h1>Reset your password</h1>
      <ForgotPasswordForm csrfToken={session?.csrf_token} />
    </main>
  )
}
