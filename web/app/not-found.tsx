import type { Metadata } from 'next'
import { SiteHeader } from '@/components/site-header/site-header'
import PublicNotFound from './(public)/not-found'

export const metadata: Metadata = { title: 'Page not found · Lotline' }

/** Shown for an address with no page, and by a page whose layout has no header. */
export default function NotFound() {
  return (
    <>
      <SiteHeader />
      <PublicNotFound />
    </>
  )
}
