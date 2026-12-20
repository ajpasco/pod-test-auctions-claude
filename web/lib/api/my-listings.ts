import { createClient } from './generated/client/index.ts'
import { readMyListings } from './generated/sdk.gen.ts'
import type { MyListingOut } from './generated/types.gen.ts'

interface Read {
  listings: MyListingOut[]
  /** When they were read, for the time left. */
  now: number
}

/**
 * Every listing the signed-in person published, newest first. For server components, which pass on
 * the cookies of the person asking.
 */
export async function getMyListings(apiUrl: string, cookie: string): Promise<Read> {
  const { data, response, error } = await readMyListings({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return { listings: data.listings, now: Date.now() }
  throw new Error(`The API did not give the listings: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
