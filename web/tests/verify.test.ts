import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { CHECKS, passes, type Shown, type Verdict, verify } from '../lib/verify/checks.ts'
import { explain, failedAt } from '../lib/verify/explain.ts'
import { body, FIRST_PREVIOUS, fingerprint, receiptCode } from '../lib/verify/fingerprints.ts'
import type { LogEntry, SavedLog } from '../lib/verify/types.ts'

// pytest runs the same shared logs in api/tests/log/test_checks.py.
const folder = new URL('../../tests/vectors/auctions/', import.meta.url)

interface Case {
  name: string
  log: SavedLog
  /** Each entry the page and the verifier name, and why. */
  marked: { seq: number; why: string }[]
  expected: {
    failed: string[]
    bids: number
    winner: number | null
    price: number | null
    winning_maximum: number | null
    runner_up_maximum: number | null
    increment: number | null
    final_fingerprint: string
  }
}

function shared(name: string, from = folder): Case {
  return JSON.parse(readFileSync(new URL(`${name}.json`, from), 'utf8'))
}

const sealedFolder = new URL('../../tests/vectors/sealed/', import.meta.url)

/** Fingerprinted again after a change, with each bid's code, as a dishonest server would. */
async function rehash(log: SavedLog) {
  let previous = FIRST_PREVIOUS
  for (const [place, entry] of log.entries.entries()) {
    entry.seq = place + 1
    entry.previous = previous
    entry.hash = previous = await fingerprint(previous, body(entry))
    if (entry.kind === 'bid') entry.code = receiptCode(entry.data.bid as number, entry.hash)
  }
  return log
}

const marks = (verdict: Verdict) => verdict.faults.map(({ seq, why }) => ({ seq, why }))

const names = readdirSync(folder)
  .filter((file) => file.endsWith('.json'))
  .map((file) => file.slice(0, -'.json'.length))

function result(verdict: Verdict) {
  return {
    failed: verdict.failed,
    bids: verdict.bids,
    winner: verdict.winner,
    price: verdict.price,
    winning_maximum: verdict.winningMaximum,
    runner_up_maximum: verdict.runnerUpMaximum,
    increment: verdict.increment,
    final_fingerprint: verdict.finalFingerprint,
  }
}

test('the checks are the five the page shows, in its order', () => {
  assert.deepEqual([...CHECKS], ['chain', 'seals', 'rules', 'late', 'seller'])
})

test('every shared log is here', () => {
  for (const name of [
    'technics',
    'no-bids',
    'one-bidder',
    'extensions-ties-raise',
    'bad-changed',
    'bad-missing',
    'bad-swapped',
    'bad-late',
    'bad-salt',
    'bad-price',
    'bad-seller',
    'bad-lot',
    'bad-code',
    'bad-start',
    'bad-file-price',
    'bad-no-extension',
    'bad-below-minimum',
    'bad-backwards',
    'bad-before-open',
  ]) {
    assert.ok(names.includes(name), name)
  }
})

for (const name of names) {
  test(`shared log ${name}: the expected checks and result`, async () => {
    const { log, expected, name: about } = shared(name)
    assert.deepEqual(result(await verify(log)), expected, about)
  })

  test(`shared log ${name}: names the entries it should`, async () => {
    const { log, marked, name: about } = shared(name)
    const verdict = await verify(log)
    assert.deepEqual(marks(verdict), marked, about)
    // Every failed check names something (BUG-175).
    if (!verdict.passed) assert.ok(verdict.faults.length > 0, about)
  })
}

test('the Technics sale passes all five: Bidder 4, $780, $790, $770 and $10', async () => {
  const verdict = await verify(shared('technics').log)
  assert.deepEqual(verdict.failed, [])
  assert.equal(verdict.passed, true)
  assert.deepEqual(
    [verdict.winner, verdict.price, verdict.winningMaximum, verdict.runnerUpMaximum, verdict.increment],
    [4, 780_00, 790_00, 770_00, 10_00],
  )
})

test('a lot with no bids passes with no winner', async () => {
  const verdict = await verify(shared('no-bids').log)
  assert.deepEqual(verdict.failed, [])
  assert.deepEqual([verdict.winner, verdict.price, verdict.bids], [null, null, 0])
})

test('one bidder wins at the starting price with no runner-up', async () => {
  const verdict = await verify(shared('one-bidder').log)
  assert.deepEqual(verdict.failed, [])
  assert.equal(verdict.price, 250_00)
  assert.equal(verdict.runnerUpMaximum, null)
})

for (const [name, failed] of [
  ['bad-changed', ['chain']],
  ['bad-missing', ['chain']],
  ['bad-swapped', ['chain']],
  ['bad-late', ['late']],
  ['bad-salt', ['seals']],
  ['bad-price', ['rules']],
  ['bad-seller', ['seller']],
  ['bad-lot', ['chain']],
  ['bad-code', ['chain']],
  ['bad-start', ['chain']],
  ['bad-file-price', ['rules']],
  ['bad-no-extension', ['late']],
  ['bad-below-minimum', ['late']],
  ['bad-backwards', ['late']],
  ['bad-before-open', ['late']],
] as const) {
  test(`${name} fails the right check`, async () => {
    assert.deepEqual((await verify(shared(name).log)).failed, failed)
  })
}

test('a recorded result that differs from the closed entry fails the rules', async () => {
  const { log } = shared('technics')
  assert.deepEqual((await verify({ ...log, winner: 3 })).failed, ['rules'])
})

test('nonsense fails every check without throwing', async () => {
  const verdict = await verify({ entries: [{ seq: 'one' }] } as unknown as SavedLog)
  assert.deepEqual(verdict.failed, [...CHECKS])
})

test('the checks ask no server: they run on the log they are given', async () => {
  const fetching = globalThis.fetch
  globalThis.fetch = () => {
    throw new Error('The checks called a server')
  }
  try {
    assert.deepEqual((await verify(shared('technics').log)).failed, [])
  } finally {
    globalThis.fetch = fetching
  }
})

// REQ-19 AC2 and REQ-20: what each spoiled file names.

test('an entry that names another lot fails the chain at that entry', async () => {
  const verdict = await verify(shared('bad-lot').log)
  assert.deepEqual(verdict.failed, ['chain'])
  assert.deepEqual(marks(verdict), [{ seq: 4, why: 'break' }])
  assert.equal(explain(verdict.faults, shared('bad-lot').log), 'The log breaks at bid 3.')
})

test('a wrong code, start or file price names its entry', async () => {
  assert.equal(failedAt((await verify(shared('bad-code').log)).faults), 'Check failed at bid 5.')
  assert.equal(failedAt((await verify(shared('bad-start').log)).faults), 'Check failed at the opening entry.')
  const { log } = shared('bad-file-price')
  const verdict = await verify(log)
  assert.equal(failedAt(verdict.faults), 'Check failed at the closed entry.')
  assert.equal(explain(verdict.faults, log), 'The recorded winner and price don’t match the closed entry.')
})

// BUG-181: the file must be the lot the page shows, with the result it shows.

const technicsShown: Shown = { lot: 1254, status: 'sold', winner: 4, price: 780_00 }

test('a log of the lot shown, with its result, passes', async () => {
  assert.deepEqual((await verify(shared('technics').log, technicsShown)).failed, [])
  const lamp: Shown = { lot: 1249, status: 'unsold', winner: null, price: null }
  assert.deepEqual((await verify(shared('no-bids').log, lamp)).failed, [])
})

for (const [field, shown, failed] of [
  ['the lot number', { ...technicsShown, lot: 1300 }, ['chain']],
  ['the status', { ...technicsShown, status: 'unsold' }, ['chain']],
  ['the winner', { ...technicsShown, winner: 2 }, ['rules']],
  ['the price', { ...technicsShown, price: 790_00 }, ['rules']],
] as const) {
  test(`a log whose ${field} is not the lot shown's fails`, async () => {
    const { log } = shared('technics')
    const verdict = await verify(log, shown)
    assert.deepEqual(verdict.failed, failed)
    assert.deepEqual(verdict.faults.map(({ seq, why, name }) => ({ seq, why, name })), [{ seq: null, why: 'shown', name: field }])
    assert.equal(explain(verdict.faults, log), `The file’s ${field.replace('the ', '')} is not this lot’s.`)
    assert.equal(failedAt(verdict.faults), 'Check failed.')
  })
}

// BUG-175: logs fingerprinted again after a change still name an entry.

test('renumbered bids name the first one out of place', async () => {
  const log = shared('technics').log
  const bids = log.entries.filter((entry) => entry.kind === 'bid')
  ;[bids[2]!.data.bid, bids[3]!.data.bid] = [bids[3]!.data.bid!, bids[2]!.data.bid!]
  const verdict = await verify(await rehash(log))
  assert.ok(verdict.failed.includes('chain'))
  // Its seal no longer matches the reveal's maximum for that number either.
  assert.ok(marks(verdict).some(({ seq }) => seq === 4))
})

test('a reveal that is not second to last is named', async () => {
  const log = shared('technics').log
  const reveal = log.entries.findIndex((entry) => entry.kind === 'revealed')
  const [moved] = log.entries.splice(reveal, 1)
  log.entries.splice(reveal - 1, 0, moved!)
  const verdict = await verify(await rehash(log))
  assert.ok(verdict.failed.includes('chain'))
  assert.ok(marks(verdict).some(({ seq, why }) => seq === reveal && why === 'break'))
})

for (const kind of ['closed', 'cancelled'] as const) {
  test(`an extra ${kind} entry is named`, async () => {
    const log = shared('technics').log
    const extra: LogEntry = { ...log.entries[0]!, kind, data: { time: 1 } }
    log.entries.splice(3, 0, extra)
    const verdict = await verify(await rehash(log))
    assert.ok(verdict.failed.includes('chain'))
    assert.ok(marks(verdict).some(({ seq, why }) => seq === 4 && why === 'break'))
  })
}

test('an extension its bid does not give is named', async () => {
  const log = shared('extensions-ties-raise').log
  const extension = log.entries.find((entry) => entry.kind === 'extended')!
  extension.data.ends = (extension.data.ends as number) + 60_000
  const verdict = await verify(await rehash(log))
  assert.deepEqual(verdict.failed, ['late'])
  assert.ok(marks(verdict).some(({ seq }) => seq === extension.seq))
  assert.match(explain(verdict.faults, log), /breaks? the timing rules\./)
})

test('a changed maximum names its bid, not the reveal that holds it', async () => {
  const log = shared('technics').log
  const reveal = log.entries.find((entry) => entry.kind === 'revealed')!
  ;(reveal.data.bids as { maximum: number }[])[5]!.maximum = 460_00
  const verdict = await verify(log)
  assert.deepEqual(marks(verdict), [{ seq: 7, why: 'seal' }])
  assert.equal(explain(verdict.faults, log), 'Bid 6 doesn’t match its seal.')
})

test('a reveal with another break as well is named beside the bid', async () => {
  const log = shared('technics').log
  const reveal = log.entries.find((entry) => entry.kind === 'revealed')!
  ;(reveal.data.bids as { maximum: number }[])[5]!.maximum = 460_00
  reveal.lot = 1300
  const verdict = await verify(log)
  assert.ok(marks(verdict).some(({ seq, why }) => seq === reveal.seq && why === 'break'))
})

test('a reveal whose maximum is not a number names the reveal', async () => {
  const log = shared('technics').log
  const reveal = log.entries.find((entry) => entry.kind === 'revealed')!
  ;(reveal.data.bids as { maximum: unknown }[])[5]!.maximum = 'lots'
  const verdict = await verify(await rehash(log))
  assert.ok(verdict.failed.includes('seals'))
  assert.deepEqual(marks(verdict), [{ seq: reveal.seq, why: 'break' }])
})

// Logs whose maximums are still sealed: only the chain, and no result.

for (const name of ['live', 'cancelled', 'live-changed']) {
  test(`sealed log ${name}: only the chain, and no result`, async () => {
    const { log, expected, marked } = shared(name, sealedFolder) as Case & {
      expected: { ran: string[]; failed: string[] }
    }
    const verdict = await verify(log)
    assert.equal(verdict.sealed, true)
    assert.deepEqual(verdict.ran, expected.ran)
    assert.deepEqual(verdict.failed, expected.failed)
    assert.deepEqual(marks(verdict), marked)
    assert.deepEqual([verdict.winner, verdict.price, verdict.winningMaximum], [null, null, null])
  })
}

test('a live log that has closed entries in it fails the chain', async () => {
  const { log } = shared('technics')
  const verdict = await verify({ ...log, status: 'live' })
  assert.deepEqual(verdict.failed, ['chain'])
  const kinds = marks(verdict).map(({ seq }) => log.entries[seq! - 1]!.kind)
  assert.deepEqual(kinds, ['revealed', 'closed'])
})

test('a live file shown as a sold lot fails without throwing', async () => {
  const { log } = shared('live', sealedFolder)
  const verdict = await verify(log, technicsShown)
  assert.deepEqual(verdict.failed, ['chain', 'seals', 'rules'])
  assert.deepEqual(
    verdict.faults.map(({ name }) => name),
    ['the status', 'the winner', 'the price', 'bid 5'],
  )
})

test('entries that are not objects fail the chain without throwing', async () => {
  const { log } = shared('technics')
  const reveal = log.entries.find((entry) => entry.kind === 'revealed')!
  ;(reveal.data.bids as { maximum: number }[])[5]!.maximum = 460_00
  const verdict = await verify({ ...log, entries: [...log.entries, null as unknown as LogEntry] })
  assert.ok(verdict.failed.includes('chain'))
  assert.ok(verdict.failed.includes('seals'))
})

// The review's high, with BUG-181: the page shows a closed lot, so every check runs whatever the
// file's status says, and a check that did not run never passes.

test('a clean log of another lot is refused', async () => {
  const verdict = await verify(shared('one-bidder').log, technicsShown)
  assert.equal(verdict.passed, false)
  assert.deepEqual(verdict.ran, [...CHECKS])
  assert.deepEqual(verdict.failed, ['chain', 'rules'])
  assert.deepEqual(
    verdict.faults.filter(({ why }) => why === 'shown').map(({ name }) => name),
    ['the lot number', 'the winner', 'the price'],
  )
})

for (const [name, served] of [
  ['an empty scheduled file', (log: SavedLog) => ({ ...log, status: 'scheduled', winner: null, price: null, entries: [] })],
  ['a cut-off live file', () => shared('live', sealedFolder).log],
] as const) {
  test(`a sold lot served ${name} runs every check and is refused`, async () => {
    const verdict = await verify(served(shared('technics').log) as SavedLog, technicsShown)
    assert.equal(verdict.sealed, false)
    assert.deepEqual(verdict.ran, [...CHECKS])
    assert.equal(verdict.passed, false)
    for (const check of ['chain', 'rules'] as const) assert.ok(verdict.failed.includes(check), check)
    assert.deepEqual([verdict.winner, verdict.price], [null, null])
  })
}

test('a check that did not run never passes', async () => {
  const sealed = await verify(shared('live', sealedFolder).log)
  assert.deepEqual(CHECKS.map((check) => passes(sealed, check)), [true, false, false, false, false])
  const technics = await verify(shared('technics').log, technicsShown)
  assert.deepEqual(CHECKS.map((check) => passes(technics, check)), [true, true, true, true, true])
  const spoiled = await verify(shared('bad-salt').log, technicsShown)
  assert.deepEqual(CHECKS.map((check) => passes(spoiled, check)), [true, false, true, true, true])
})
