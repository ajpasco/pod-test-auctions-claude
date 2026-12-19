import { headers } from 'next/headers'
import { SiteHeader } from '@/components/site-header/site-header'
import { getMe } from '@/lib/api/me'
import { env } from '@/lib/env'
import styles from './page.module.css'

export default async function StartPage() {
  const cookie = (await headers()).get('cookie') ?? ''
  const me = await getMe(env().API_INTERNAL_URL, cookie)
  return (
    <>
      <SiteHeader name={me?.display_name} />
      <main className={styles.main}>
        <h1 className={styles.title}>Auctions that end fairly and that anyone can check.</h1>
      </main>
    </>
  )
}
