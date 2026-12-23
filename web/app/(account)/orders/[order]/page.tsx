import type { Metadata } from 'next'
import { headers } from 'next/headers'
import { notFound, redirect } from 'next/navigation'
import { cache } from 'react'
import { OrderView } from '@/components/order/order'
import { SiteHeader } from '@/components/site-header/site-header'
import { getOrder } from '@/lib/api/orders'
import { env } from '@/lib/env'

interface Props {
  params: Promise<{ order: string }>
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

/** An order, open only to its buyer and its seller (REQ-8 AC8). */
export default async function OrderPage({ params }: Props) {
  const order = await read((await params).order)
  if (order === 'sign in') redirect('/sign-in')
  if (order === 'not found') notFound()
  return (
    <>
      <SiteHeader />
      <main>
        <OrderView order={order} />
      </main>
    </>
  )
}
