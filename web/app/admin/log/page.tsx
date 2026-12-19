import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound } from 'next/navigation'
import { AdminLog } from '@/components/admin-log/admin-log'
import { getAdminLog } from '@/lib/api/admin-log'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

export const metadata: Metadata = { title: 'Admin log · Lotline' }

interface Props {
  searchParams: Promise<{ page?: string | string[] }>
}

export default async function AdminLogPage({ searchParams }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  // The layout does not run again when a link leads here from another admin page.
  if (!session?.is_admin) notFound()
  // The API reads anything that is not a page number as the first page.
  const page = Number((await searchParams).page ?? 1)
  return (
    <main>
      <AdminLog log={await getAdminLog(env().API_INTERNAL_URL, cookie, page)} />
    </main>
  )
}
