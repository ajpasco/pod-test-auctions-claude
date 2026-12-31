import type { Metadata } from 'next'
import { headers } from 'next/headers'
import Link from 'next/link'
import { redirect } from 'next/navigation'
import { returnTo } from '@/components/sign-in-form/return-to'
import { SignInForm } from '@/components/sign-in-form/sign-in-form'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import styles from './page.module.css'

export const metadata: Metadata = { title: 'Sign in · Lotline' }

interface Props {
  /** `next` is the page to go to after signing in, when it is on this site. */
  searchParams: Promise<{ next?: string | string[] }>
}

export default async function SignInPage({ searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  if (await getSession(env().API_INTERNAL_URL, cookie)) redirect('/')
  return (
    <main className={styles.page}>
      <Link href="/" className={styles.logo}>
        Lotline
      </Link>
      <h1>Sign in</h1>
      <SignInForm next={returnTo((await searchParams).next)} />
    </main>
  )
}
