import type { Feature } from './feature.ts'

export const profile: Feature = {
  label: 'My profile',
  href: (accountId) => `/profiles/${accountId}`,
  place: 'profile',
  audience: 'signed-in',
  ready: false,
}
