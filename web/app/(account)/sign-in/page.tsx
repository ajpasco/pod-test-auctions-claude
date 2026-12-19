import type { Metadata } from 'next'
import { headers } from 'next/headers'
import Link from 'next/link'
import { redirect } from 'next/navigation'
import { SignInForm } from '@/components/sign-in-form/sign-in-form'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import styles from './page.module.css'

export const metadata: Metadata = { title: 'Sign in · Lotline' }

export default async function SignInPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  if (await getSession(env().API_INTERNAL_URL, cookie)) redirect('/')
  return (
    <main className={styles.page}>
      <Link href="/" className={styles.logo}>
        Lotline
      </Link>
      <h1>Sign in</h1>
      <SignInForm />
    </main>
  )
}
