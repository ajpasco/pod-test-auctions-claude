// The separate verifier, run as anyone would run it: node verify.mjs auction-log.json.
// checks/test runs this file with Node's test runner.

import assert from 'node:assert/strict'
import { execFile } from 'node:child_process'
import { mkdtempSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import { verify } from '../../web/lib/verify/checks.ts'
import { failedAt, label } from '../../web/lib/verify/explain.ts'

const here = fileURLToPath(new URL('.', import.meta.url))
const verifier = join(here, 'verify.mjs')
const vectors = fileURLToPath(new URL('../../tests/vectors/', import.meta.url))
const scratch = mkdtempSync(join(tmpdir(), 'lotline-verifier-'))

function shared(name, folder = 'auctions') {
  return JSON.parse(readFileSync(join(vectors, folder, `${name}.json`), 'utf8'))
}

/** Writes `content` to a file and runs the verifier on it, with `options` for Node. */
async function run(content, { name = 'auction-log.json', node = [] } = {}) {
  const file = join(scratch, name)
  if (content !== undefined) writeFileSync(file, typeof content === 'string' ? content : JSON.stringify(content))
  try {
    const { stdout, stderr } = await promisify(execFile)(process.execPath, [...node, verifier, file])
    return { code: 0, stdout, stderr }
  } catch (error) {
    return { code: error.code, stdout: error.stdout, stderr: error.stderr }
  }
}

test('the Technics sale: every check passes, Bidder 4 at $780, exit 0', async () => {
  const { code, stdout, stderr } = await run(shared('technics').log)
  assert.equal(code, 0, stderr)
  for (const line of [
    'Pass  Entries are unbroken and in order',
    'Pass  All 9 maximums match their seals',
    'Pass  The rules give the same winner and price',
    'Pass  No bids after the end',
    'Pass  No bids from the seller',
    'Result verified.',
    'Winner: Bidder 4',
    'Final price: $780',
  ]) {
    assert.ok(stdout.split('\n').includes(line), line)
  }
  assert.doesNotMatch(stdout, /Fail/)
})

test('a lot with no bids passes with no winner', async () => {
  const { code, stdout } = await run(shared('no-bids').log)
  assert.equal(code, 0)
  assert.match(stdout, /No bids, so there is no winner or price\./)
})

const spoiled = readdirSync(join(vectors, 'auctions'))
  .filter((file) => file.startsWith('bad-') && file.endsWith('.json'))
  .map((file) => file.slice(0, -'.json'.length))

for (const name of spoiled) {
  test(`${name}: the same failed check and entry as the page, exit 1`, async () => {
    const { log, expected } = shared(name)
    const page = await verify(log)
    const { code, stdout } = await run(log)
    assert.equal(code, 1)
    const lines = stdout.split('\n')
    for (const check of page.ran) {
      const word = expected.failed.includes(check) ? 'Fail' : 'Pass'
      assert.ok(lines.includes(`${word}  ${label(check, page.bids)}`), `${word} ${check}`)
    }
    assert.ok(lines.includes('Check failed.'))
    assert.ok(lines.includes(failedAt(page.faults)), failedAt(page.faults))
    assert.notEqual(failedAt(page.faults), 'Check failed.')
  })
}

test('a live log: it checks the chain, says the maximums are still sealed, and claims no result', async () => {
  const { code, stdout } = await run(shared('live', 'sealed').log)
  assert.equal(code, 0)
  assert.ok(stdout.split('\n').includes('Pass  Entries are unbroken and in order'))
  assert.match(stdout, /still sealed/)
  for (const claim of ['seals', 'Winner', 'Final price', 'Result verified', 'Final fingerprint']) {
    assert.ok(!stdout.includes(claim), claim)
  }
})

test('a changed live log fails its chain, exit 1', async () => {
  const { code, stdout } = await run(shared('live-changed', 'sealed').log)
  assert.equal(code, 1)
  assert.match(stdout, /Fail {2}Entries are unbroken and in order/)
  assert.match(stdout, /Check failed at bid 2\./)
})

test('a cancelled log checks its chain and claims no result', async () => {
  const { code, stdout } = await run(shared('cancelled', 'sealed').log)
  assert.equal(code, 0)
  assert.match(stdout, /cancelled, so the maximums are still sealed/)
  assert.ok(!stdout.includes('Winner'))
})

for (const [about, content, said] of [
  ['a missing file', undefined, /^There is no file at .+ that can be read\.\n$/],
  ['a file that is not JSON', '{"lot": 1254,', /^auction-log\.json is not JSON, so it is not a saved bid log\.\n$/],
  ['another JSON file', { name: 'a shopping list', items: ['eggs'] }, /^auction-log\.json is not a Lotline bid log/],
  ['JSON that is not an object', '[1, 2, 3]', /^auction-log\.json is not a Lotline bid log/],
]) {
  test(`${about}: one plain sentence, no stack trace, exit 2`, async () => {
    const name = content === undefined ? 'nowhere.json' : 'auction-log.json'
    const { code, stdout, stderr } = await run(content, { name })
    assert.equal(code, 2)
    assert.equal(stdout, '')
    assert.match(stderr, said)
    assert.equal(stderr.trim().split('\n').length, 1)
    assert.doesNotMatch(stderr, /\bat \S+:\d+|Error/)
  })
}

test('no file named: the usage, exit 2', async () => {
  const done = await promisify(execFile)(process.execPath, [verifier]).catch((error) => error)
  assert.equal(done.code, 2)
  assert.equal(done.stderr, 'Usage: node verify.mjs auction-log.json\n')
})

test('with no network it gives the same result', async () => {
  // Every way out is shut before the verifier starts: fetch, sockets and name lookups throw.
  const offline = join(scratch, 'offline.mjs')
  writeFileSync(
    offline,
    `import net from 'node:net'
import dns from 'node:dns'
const refuse = () => { throw new Error('The verifier reached for the network') }
globalThis.fetch = refuse
net.Socket.prototype.connect = refuse
net.connect = net.createConnection = refuse
dns.lookup = dns.promises.lookup = refuse
`,
  )
  for (const name of ['technics', 'bad-salt']) {
    const { log } = shared(name)
    const online = await run(log)
    const without = await run(log, { node: ['--import', offline] })
    assert.deepEqual(without, online, name)
  }
})

test('it carries an open-source license and its own README', () => {
  assert.match(readFileSync(join(here, 'LICENSE'), 'utf8'), /^MIT License/)
  const readme = readFileSync(join(here, 'README.md'), 'utf8')
  assert.match(readme, /node verify\.mjs auction-log\.json/)
  assert.match(readme, /no account, no network and no install/)
})

test('it imports nothing but Node and the checks the page runs', () => {
  const source = readFileSync(verifier, 'utf8')
  const imports = [...source.matchAll(/(?:from|import\()\s*'([^']+)'/g)].map(([, name]) => name).sort()
  assert.deepEqual(imports, ['../../web/lib/format.ts', '../../web/lib/verify/checks.ts', '../../web/lib/verify/explain.ts', 'node:fs/promises', 'node:path'])
})

// BUG-225: a copy made as the README says works, and a copy of only the two folders still answers a
// wrong file with one plain sentence.

const { cpSync, mkdirSync } = await import('node:fs')
const root = fileURLToPath(new URL('../../', import.meta.url))

/** Copies the named paths of the repository into an empty folder, where they were relative to each
 * other, and runs the copied verifier on `content`. */
async function runCopy(paths, content) {
  const copy = mkdtempSync(join(tmpdir(), 'lotline-verifier-copy-'))
  for (const path of paths) {
    mkdirSync(join(copy, path, '..'), { recursive: true })
    cpSync(join(root, path), join(copy, path), { recursive: true })
  }
  const file = join(copy, 'auction-log.json')
  if (content !== undefined) writeFileSync(file, JSON.stringify(content))
  try {
    const { stdout, stderr } = await promisify(execFile)(process.execPath, [join(copy, 'tools/verifier/verify.mjs'), file], { cwd: copy })
    return { code: 0, stdout, stderr }
  } catch (error) {
    return { code: error.code, stdout: error.stdout, stderr: error.stderr }
  }
}

test('the README names every file a copy of the verifier needs', () => {
  const readme = readFileSync(join(here, 'README.md'), 'utf8')
  for (const path of ['tools/verifier/', 'web/lib/verify/', 'web/lib/format.ts']) assert.ok(readme.includes(path), path)
})

test('a copy made as the README says checks the Technics sale, exit 0', async () => {
  const { code, stdout, stderr } = await runCopy(['tools/verifier', 'web/lib/verify', 'web/lib/format.ts'], shared('technics').log)
  assert.equal(code, 0, stderr)
  assert.ok(stdout.split('\n').includes('Result verified.'))
})

test('a copy of only the two folders answers a missing file with one sentence, exit 2', async () => {
  const { code, stdout, stderr } = await runCopy(['tools/verifier', 'web/lib/verify'], undefined)
  assert.equal(code, 2)
  assert.equal(stdout, '')
  assert.match(stderr, /^There is no file at .+ that can be read\.\n$/)
  assert.doesNotMatch(stderr, /\bat \S+:\d+|Error/)
})
