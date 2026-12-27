import { type Answer, call } from './client.ts'
import { createClient } from './generated/client/index.ts'
import { readSession, readWatches, stopWatching, watch } from './generated/sdk.gen.ts'
import type { SessionOut, WatchesOut } from './generated/types.gen.ts'

/**
 * One page of the lots the signed-in person watches, 24 a page, or null when nobody is signed in.
 * For server components, which pass on the cookies of the person asking. The API reads anything
 * that is not a page number as the first page.
 */
export async function getWatches(apiUrl: string, cookie: string, page: number): Promise<WatchesOut | null> {
  const { data, response, error } = await readWatches({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    query: { page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  if (response?.status === 401) return null
  throw new Error(`The API did not give the watchlist: ${response?.status ?? 'no answer'}`, { cause: error })
}

/** Watches a lot, or stops, from the browser. Asking twice is the same as once. */
export function setWatched(auctionId: number, isWatched: boolean, csrfToken: string): Promise<Answer<unknown>> {
  const send = isWatched ? watch : stopWatching
  return call(async (options) => {
    const result = await send({
      ...options,
      path: { auction_id: auctionId },
      headers: { 'X-CSRF-Token': csrfToken },
    })
    // A 204 has no body, so its data is empty: it is still an answer.
    return result.response?.ok ? { ...result, data: null } : result
  })
}

/** Who is signed in, read from the browser. The answer's data is null for a visitor. */
export function readSessionNow(): Promise<Answer<SessionOut | null>> {
  return call(async (options) => {
    const result = await readSession(options)
    return result.response?.status === 401 ? { ...result, data: null, error: undefined } : result
  })
}
