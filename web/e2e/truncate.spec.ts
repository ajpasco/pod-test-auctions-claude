import { execFileSync, spawn } from 'node:child_process'
import { once } from 'node:events'
import { expect, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { loadSampleData } from './support/session.ts'

// BUG-176. A test's reset empties the tables while the app may still be answering a request from the
// test before. TRUNCATE locks users first and then each table that refers to it. An app transaction
// that has already read one of those tables and then reads users waits for the TRUNCATE, which waits
// for it, and PostgreSQL ends one of them with "deadlock detected". The reset must still empty them.

const api = { cwd: '../api' }

/** Counts the rows of a table in the tests' own database. */
function count(table: string) {
  const code =
    'import os, psycopg, sys\n' +
    'print(psycopg.connect(os.environ["DATABASE_URL"]).execute(' +
    '"SELECT count(*) FROM " + sys.argv[1]).fetchone()[0])'
  return Number(execFileSync('uv', ['run', '--quiet', 'python', '-c', code, table], api))
}

/**
 * Plays the app's side: a transaction that reads `first`, waits until a TRUNCATE is waiting for it,
 * then runs `second`, which needs a lock on users, and commits. It prints "ready" once it holds the
 * first lock.
 */
function appTransaction(first: string, second: string) {
  const code = `
import os, sys, time, psycopg
url = os.environ["DATABASE_URL"]
waiting = """SELECT 1 FROM pg_locks
WHERE NOT granted AND mode = 'AccessExclusiveLock'
AND database = (SELECT oid FROM pg_database WHERE datname = current_database())"""
with psycopg.connect(url) as app, psycopg.connect(url, autocommit=True) as watch:
    # PostgreSQL ends the side that looks for the deadlock first. Looking later here makes that the
    # TRUNCATE every time, which is the case that failed the tests.
    app.execute("SET deadlock_timeout = '10s'")
    app.execute(sys.argv[1]).fetchall()
    print("ready", flush=True)
    deadline = time.monotonic() + 20
    while not watch.execute(waiting).fetchone():
        if time.monotonic() > deadline:
            sys.exit("no TRUNCATE waited for this transaction")
        time.sleep(0.01)
    app.execute(sys.argv[2]).fetchall()
    app.commit()
`
  const child = spawn('uv', ['run', '--quiet', 'python', '-c', code, first, second], {
    ...api,
    stdio: ['ignore', 'pipe', 'inherit'],
  })
  const ready = new Promise<void>((resolve, reject) => {
    child.stdout.on('data', (data: Buffer) => {
      if (data.toString().includes('ready')) resolve()
    })
    child.once('exit', (code) => reject(new Error(`the app's transaction ended early: ${code}`)))
  })
  return { child, ready }
}

const cases = [
  // The deadlock in the server's log: a request read another table, then its user by ID.
  { name: 'a request reads its user', first: 'SELECT * FROM sessions', second: 'SELECT * FROM users WHERE id = 1' },
  // A write that checks a foreign key to users takes a row lock on it.
  {
    name: 'a write checks its user',
    first: 'SELECT * FROM listings',
    second: 'SELECT id FROM users WHERE id = 1 FOR KEY SHARE',
  },
]

for (const { name, first, second } of cases) {
  test(`the reset empties the tables when ${name} at the same time`, async () => {
    test.setTimeout(60_000)
    loadSampleData()
    expect(count('users')).toBeGreaterThan(0)
    const { child, ready } = appTransaction(first, second)
    const exited = once(child, 'exit')
    await ready

    truncate('users, rate_limits CASCADE')

    const [code] = await exited
    expect(code).toBe(0)
    expect(count('users')).toBe(0)
    expect(count('sessions')).toBe(0)
  })
}
