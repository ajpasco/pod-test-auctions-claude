import type { Feature } from '@/lib/features/feature'

const ready = { place: 'main', audience: 'everyone', ready: true } as const

/** The features the tests show, so no test changes when a story marks a real one ready. */
export const features: Feature[] = [
  { ...ready, label: 'First feature', href: '/' },
  { ...ready, label: 'Second feature', href: '/second' },
  { ...ready, label: 'Third feature', href: '/third' },
  { ...ready, label: 'Unfinished feature', href: '/unfinished', ready: false },
  { ...ready, label: 'Signed-in feature', href: '/signed-in', audience: 'signed-in' },
  { ...ready, label: 'Profile feature', href: '/own', audience: 'signed-in', place: 'profile' },
  // As short as a real label gets. Only an admin sees it, so the other tests' menus stay as they are.
  { ...ready, label: 'Sell', href: '/sell', audience: 'admins' },
]
