import { createClient } from './generated/client/index.ts'
import { readMyListings } from './generated/sdk.gen.ts'
import type { MyListingOut } from './generated/types.gen.ts'

interface Read {
  listings: MyListingOut[]
  /** When they were read, for the time left. */
  now: number
  page: number
  pages: number
  /** Every lot on every page. */
  total: number
}

/**
 * One page of the listings the signed-in person published, newest first, 24 a page. For server
 * components, which pass on the cookies of the person asking. The API reads anything that is not
 * a page number as the first page.
 */
export async function getMyListings(apiUrl: string, cookie: string, page: number): Promise<Read> {
  const { data, response, error } = await readMyListings({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    query: { page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return { listings: data.listings, now: Date.now(), page: data.page ?? page, pages: data.pages, total: data.total }
  throw new Error(`The API did not give the listings: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
