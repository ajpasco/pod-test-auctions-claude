import { call } from '@/lib/api/client'
import { readLots } from '@/lib/api/generated/sdk.gen'

// A reading is wrong by at most half the time its answer took.
const closeEnough = 1000
// After three failed tries, it tries again this long after (BUG-87).
const retryAfter = 5000

/**
 * How far the server's clock is ahead of this page's steady clock, `performance.now()`, in
 * milliseconds. The steady clock does not move when the device corrects its own, so neither do
 * countdowns (BUG-87).
 */
let ahead: number | undefined
let isAsking = false
/** The device's clock less the steady clock when last looked at. A change means a jump or a sleep. */
let drift = 0

const deviceDrift = () => Date.now() - performance.now()

/**
 * Finds the server's clock. Until the API answers, it is taken to be `rendered`, the server's time
 * when it made the page, so it is behind by the time the page took to load. It asks again whenever
 * the device's clock jumps or the page comes back into view, and keeps asking until it gets an answer.
 */
export function findServerClock(rendered: number) {
  if (ahead !== undefined) return
  ahead = rendered - performance.now()
  drift = deviceDrift()
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') void ask()
  })
  setInterval(() => {
    const now = deviceDrift()
    if (Math.abs(now - drift) < closeEnough) return
    drift = now
    void ask()
  }, closeEnough)
  void ask()
}

/** The server's time now, or undefined before `findServerClock`. */
export const serverNow = () => (ahead === undefined ? undefined : performance.now() + ahead)

async function ask() {
  if (isAsking) return
  isAsking = true
  let fastest = Infinity
  for (let tries = 0; tries < 3 && fastest > closeEnough; tries++) {
    const sent = performance.now()
    const answer = await call((options) => readLots(options))
    const took = performance.now() - sent
    if (!answer.ok || took >= fastest) continue
    fastest = took
    ahead = Date.parse(answer.data.now) - (sent + took / 2)
  }
  isAsking = false
  if (fastest === Infinity) setTimeout(() => void ask(), retryAfter)
}
