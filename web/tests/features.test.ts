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

test('the header starts with Auctions, and Verify a bid carries the shield (STR-69)', async () => {
  const { features } = await import('../lib/features/index.ts')
  const visitor = menu(features, 'main', null)
  assert.deepEqual(visitor[0], { label: 'Auctions', href: '/' })
  assert.deepEqual(
    visitor.find(({ label }) => label === 'Verify a bid'),
    { label: 'Verify a bid', href: '/verify', icon: 'shield' },
  )
  // Only Verify a bid has an icon.
  assert.deepEqual(
    menu(features, 'main', person).filter((item) => 'icon' in item).map(({ label }) => label),
    ['Verify a bid'],
  )
  assert.equal(visitor.some(({ label }) => label === 'Sell'), false)
  assert.equal(menu(features, 'main', person).some(({ label }) => label === 'Sell'), true)
})
