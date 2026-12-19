import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readSettings } from '../lib/env.ts'

const settings = {
  APP_HOST: 'app.example.com',
  API_HOST: 'api.example.com',
  API_INTERNAL_URL: 'http://api.internal:8000',
  SENTRY_DSN_WEB: 'https://public@sentry.example.com/1',
  RELEASE_COMMIT: '4f0c1d2',
}

test('settings are read when every one is set', () => {
  assert.equal(readSettings(settings).API_HOST, 'api.example.com')
})

for (const name of Object.keys(settings)) {
  for (const value of [undefined, '']) {
    test(`${name} set to ${JSON.stringify(value)} is refused by name`, () => {
      assert.throws(
        () => readSettings({ ...settings, [name]: value }),
        (error: Error) => {
          assert.match(error.message, new RegExp(`\\b${name}\\b`))
          for (const other of Object.values(settings)) assert.ok(!error.message.includes(other))
          return true
        },
      )
    })
  }
}

test('several missing settings are named together', () => {
  assert.throws(() => readSettings({}), /APP_HOST.*API_HOST.*RELEASE_COMMIT/)
})
