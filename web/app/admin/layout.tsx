import { headers } from 'next/headers'
import { notFound } from 'next/navigation'
import type { ReactNode } from 'react'
import { AdminHeader } from '@/components/admin-header/admin-header'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

/**
 * The frame of the admin pages. Anyone but an admin is told there is nothing here. The API decides
 * who may see and do what is in them.
 */
export default async function AdminLayout({ children }: { children: ReactNode }) {
  const cookie = (await headers()).get('cookie') ?? ''
  const session = await getSession(env().API_INTERNAL_URL, cookie)
  if (!session?.is_admin) notFound()
  return (
    <>
      <AdminHeader session={session} />
      {children}
    </>
  )
}
