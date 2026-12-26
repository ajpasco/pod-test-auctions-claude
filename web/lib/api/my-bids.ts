import { createClient } from './generated/client/index.ts'
import { readMyBids } from './generated/sdk.gen.ts'
import type { MyBidOut } from './generated/types.gen.ts'

interface Read {
  bids: MyBidOut[]
  /** When they were read, for the time left. */
  now: number
  page: number
  pages: number
  /** Every lot on every page. */
  total: number
}

/**
 * One page of the lots the signed-in person bid on, 24 a page, or null when nobody is signed in.
 * For server components, which pass on the cookies of the person asking. The API reads anything
 * that is not a page number as the first page.
 */
export async function getMyBids(apiUrl: string, cookie: string, page: number): Promise<Read | null> {
  const { data, response, error } = await readMyBids({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    query: { page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return { bids: data.bids, now: Date.now(), page: data.page ?? page, pages: data.pages, total: data.total }
  if (response?.status === 401) return null
  throw new Error(`The API did not give the bids: ${response?.status ?? 'no answer'}`, { cause: error })
}
