import type { Feature } from './feature.ts'

/** The way in to the admin pages, then each of them. */
export const admin: Feature[] = [
  { label: 'Admin pages', href: '/admin/invites', place: 'profile', audience: 'admins', ready: false },
  { label: 'Listings', href: '/admin/listings', place: 'admin', audience: 'admins', ready: false },
  { label: 'Accounts', href: '/admin/accounts', place: 'admin', audience: 'admins', ready: false },
  { label: 'Invites', href: '/admin/invites', place: 'admin', audience: 'admins', ready: false },
  { label: 'Admin log', href: '/admin/log', place: 'admin', audience: 'admins', ready: false },
]
