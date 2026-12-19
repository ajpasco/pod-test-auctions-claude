import type { ReactNode } from 'react'

/** A public page, with the lot dialog over it when one is open. */
export default function PublicLayout({ children, dialog }: { children: ReactNode; dialog: ReactNode }) {
  return (
    <>
      {children}
      {dialog}
    </>
  )
}
