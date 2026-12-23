import { createClient } from './generated/client/index.ts'
import { readMyBids } from './generated/sdk.gen.ts'
import type { MyBidOut } from './generated/types.gen.ts'

interface Read {
  bids: MyBidOut[]
  /** When they were read, for the time left. */
  now: number
}

/**
 * Every lot the signed-in person bid on, or null when nobody is signed in. For server components,
 * which pass on the cookies of the person asking.
 */
export async function getMyBids(apiUrl: string, cookie: string): Promise<Read | null> {
  const { data, response, error } = await readMyBids({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return { bids: data.bids, now: Date.now() }
  if (response?.status === 401) return null
  throw new Error(`The API did not give the bids: ${response?.status ?? 'no answer'}`, { cause: error })
}
