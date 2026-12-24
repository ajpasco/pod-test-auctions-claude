import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound, redirect } from 'next/navigation'
import { cache } from 'react'
import { OrderView } from '@/components/order/order'
import { SiteHeader } from '@/components/site-header/site-header'
import { getOrder } from '@/lib/api/orders'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'

interface Props {
  params: Promise<{ order: string }>
  searchParams: Promise<{ payment?: string | string[] }>
}

/** One read for the title and the page. */
const read = cache(async (order: string) => {
  const cookie = (await headers()).get('cookie') ?? ''
  return getOrder(env().API_INTERNAL_URL, cookie, order)
})

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const order = await read((await params).order)
  return {
    title: typeof order === 'string' ? 'Order · Lotline' : `${order.title} · Order · Lotline`,
  }
}

/**
 * An order, open only to its buyer and its seller (REQ-8 AC8). The provider's payment page sends
 * the buyer back here with `payment` in the address, whether they paid or left.
 */
export default async function OrderPage({ params, searchParams }: Props) {
  const order = await read((await params).order)
  if (order === 'sign in') redirect('/sign-in')
  if (order === 'not found') notFound()
  const session = await getSession(env().API_INTERNAL_URL, (await headers()).get('cookie') ?? '')
  if (!session) redirect('/sign-in')
  const { payment } = await searchParams
  return (
    <>
      <SiteHeader />
      <main>
        <OrderView order={order} returned={payment !== undefined} csrfToken={session.csrf_token} />
      </main>
    </>
  )
}
