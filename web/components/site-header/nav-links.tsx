'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import type { MenuItem } from '@/lib/features/menu'

/** One link for each entry, with the page being shown marked as the current one. */
export function NavLinks({ items, onChoose }: { items: MenuItem[]; onChoose?: () => void }) {
  const path = usePathname()
  return items.map(({ label, href }) => (
    <Link key={label} href={href} aria-current={path === href ? 'page' : undefined} onClick={onChoose}>
      {label}
    </Link>
  ))
}
