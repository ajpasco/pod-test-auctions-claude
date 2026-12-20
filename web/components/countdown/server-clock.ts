import { call } from '@/lib/api/client'
import { readLots } from '@/lib/api/generated/sdk.gen'

// A reading is wrong by at most half the time its answer took.
const closeEnough = 1000

/** How far the server's clock is ahead of this device's, in milliseconds. */
let ahead: number | undefined
let isAsked = false

/**
 * Finds the server's clock, once for the whole visit. Until the API answers, it is taken to be
 * `rendered`, the server's time when it made the page, so it is behind by the time the page took
 * to load.
 */
export function findServerClock(rendered: number) {
  ahead ??= rendered - Date.now()
  if (isAsked) return
  isAsked = true
  void ask()
}

/** The server's time now, or undefined before `findServerClock`. */
export const serverNow = () => (ahead === undefined ? undefined : Date.now() + ahead)

async function ask() {
  let fastest = Infinity
  for (let tries = 0; tries < 3 && fastest > closeEnough; tries++) {
    const sent = Date.now()
    const answer = await call((options) => readLots(options))
    const took = Date.now() - sent
    if (!answer.ok || took >= fastest) continue
    fastest = took
    ahead = Date.parse(answer.data.now) - (sent + took / 2)
  }
  // The next countdown to appear asks again.
  if (fastest === Infinity) isAsked = false
}
