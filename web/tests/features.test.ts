import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Feature } from '../lib/features/feature.ts'
import { menu } from '../lib/features/menu.ts'

const ready: Feature = {
  label: 'Ready',
  href: '/ready',
  place: 'main',
  audience: 'everyone',
  ready: true,
}
const person = { accountId: 7, isAdmin: false }
const admin = { accountId: 8, isAdmin: true }

test('a feature that is not ready is absent from the menu', () => {
  const unfinished: Feature = { ...ready, label: 'Unfinished', href: '/unfinished', ready: false }
  for (const viewer of [null, person, admin]) {
    assert.deepEqual(menu([unfinished, ready], 'main', viewer), [{ label: 'Ready', href: '/ready' }])
  }
})

test('each person sees the entries meant for them', () => {
  const features: Feature[] = [
    { ...ready, label: 'Everyone' },
    { ...ready, label: 'Signed in', audience: 'signed-in' },
    { ...ready, label: 'Admins', audience: 'admins' },
  ]
  const labels = (viewer: typeof person | null) =>
    menu(features, 'main', viewer).map(({ label }) => label)
  assert.deepEqual(labels(null), ['Everyone'])
  assert.deepEqual(labels(person), ['Everyone', 'Signed in'])
  assert.deepEqual(labels(admin), ['Everyone', 'Signed in', 'Admins'])
})

test('each menu holds only its own entries', () => {
  const features: Feature[] = [ready, { ...ready, label: 'Mine', place: 'profile' }]
  assert.deepEqual(menu(features, 'profile', person), [{ label: 'Mine', href: '/ready' }])
})

test('an address can depend on who is signed in', () => {
  const own: Feature = { ...ready, audience: 'signed-in', href: (account) => `/people/${account}` }
  assert.deepEqual(menu([own], 'main', person), [{ label: 'Ready', href: '/people/7' }])
})
