import type { ReactNode } from 'react'
import { SiteHeader } from '@/components/site-header/site-header'

/** A public page under the header, with the lot dialog over it when one is open. */
export default function PublicLayout({ children, dialog }: { children: ReactNode; dialog: ReactNode }) {
  return (
    <>
      <SiteHeader />
      {children}
      {dialog}
    </>
  )
}
