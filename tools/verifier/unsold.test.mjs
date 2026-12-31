// STR-86 (BUG-252): the verifier prints the checks the page shows. An Unsold log has the two a log
// with no bids can fail, and a Sold log all five (REQ-10 AC5, AC9).

import assert from 'node:assert/strict'
import { execFile } from 'node:child_process'
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'

const verifier = fileURLToPath(new URL('verify.mjs', import.meta.url))
const vectors = fileURLToPath(new URL('../../tests/vectors/auctions/', import.meta.url))
const scratch = mkdtempSync(join(tmpdir(), 'lotline-unsold-'))

const shared = (name) => JSON.parse(readFileSync(join(vectors, `${name}.json`), 'utf8')).log

async function run(log) {
  const file = join(scratch, 'auction-log.json')
  writeFileSync(file, JSON.stringify(log))
  try {
    const { stdout } = await promisify(execFile)(process.execPath, [verifier, file])
    return { code: 0, lines: stdout.split('\n') }
  } catch (error) {
    return { code: error.code, lines: String(error.stdout).split('\n') }
  }
}

/** The lines that give a check's Pass or Fail, in order. */
const checks = (lines) => lines.filter((line) => /^(Pass|Fail) {2}/.test(line))

test('Unsold lot 1249: only the two checks, and no winner or price, exit 0', async () => {
  const log = shared('no-bids')
  assert.equal(log.lot, 1249)
  const { code, lines } = await run(log)
  assert.equal(code, 0)
  assert.deepEqual(checks(lines), ['Pass  Entries are unbroken and in order', 'Pass  The rules give no winner'])
  assert.ok(lines.includes('No bids, so there is no winner or price.'))
})

test('Sold lot 1254: the same five checks and result as the page, exit 0', async () => {
  const { code, lines } = await run(shared('technics'))
  assert.equal(code, 0)
  assert.deepEqual(checks(lines), [
    'Pass  Entries are unbroken and in order',
    'Pass  All 9 maximums match their seals',
    'Pass  The rules give the same winner and price',
    'Pass  No bids after the end',
    'Pass  No bids from the seller',
  ])
  for (const line of [
    'Result verified.',
    'Winner: Bidder 4',
    'Final price: $780',
    'Winning maximum: $790',
    'Runner-up’s maximum: $770',
    'Increment: $10',
  ]) {
    assert.ok(lines.includes(line), line)
  }
})

test('an Unsold log with a broken entry fails "Entries are unbroken and in order", exit 1', async () => {
  const log = shared('no-bids')
  // The opened entry's start changed after it was written: its fingerprint no longer matches.
  log.entries[0].data.start += 100
  const { code, lines } = await run(log)
  assert.equal(code, 1)
  // As the page shows it: the two, the rules still giving no winner.
  assert.deepEqual(checks(lines), ['Fail  Entries are unbroken and in order', 'Pass  The rules give no winner'])
  assert.ok(lines.includes('Check failed.'))
})
