import { execFileSync } from 'node:child_process'

const api = new URL('../../../api/', import.meta.url).pathname

// The app may still be answering a request from the test before, or the worker may be on a pass.
// TRUNCATE locks the named tables first and then each table that refers to them, so a transaction
// that has read one of those and then needs a named table deadlocks with it. PostgreSQL ends one
// side. When that is the TRUNCATE, it runs again once the other side has finished (BUG-176).
const code = `
import os, sys, time, psycopg
from psycopg.errors import DeadlockDetected
for attempt in range(10):
    try:
        with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as db:
            db.execute("TRUNCATE " + sys.argv[1])
        break
    except DeadlockDetected:
        if attempt == 9:
            raise
        time.sleep(0.1)
`

/** Empties tables in the tests' own database: `truncate('users, rate_limits CASCADE')`. */
export function truncate(tables: string) {
  execFileSync('uv', ['run', '--quiet', 'python', '-c', code, tables], { cwd: api })
}
