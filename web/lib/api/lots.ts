import { type Answer, call } from './client.ts'
import { createClient } from './generated/client/index.ts'
import { readLot, readLots } from './generated/sdk.gen.ts'
import type { LotOut, LotsOut, ReadLotsData } from './generated/types.gen.ts'

type LotsQuery = NonNullable<ReadLotsData['query']>

/**
 * One page of the lots the query chooses. For server components, which pass on the cookies of the
 * person asking.
 */
export async function getLots(apiUrl: string, cookie: string, query: LotsQuery): Promise<LotsOut> {
  const { data, response, error } = await readLots({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    query,
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  throw new Error(`The API did not give the lots: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}

/**
 * Verify a bid's closed auctions: one page of sold and unsold lots, most recently closed first, 24 a
 * page (REQ-25). Null when the API did not give them. For server components.
 */
export async function getClosedLots(apiUrl: string, cookie: string, page: number): Promise<LotsOut | null> {
  try {
    return await getLots(apiUrl, cookie, {
      show: 'closed',
      sort: 'recently_closed',
      status: ['sold', 'unsold'],
      page,
    })
  } catch {
    return null
  }
}

/**
 * Asks from the browser for the lots a query chooses, to learn whether the API takes it. A price
 * bound may be the text that was typed, when it is not a price, so that the API refuses it.
 */
export function tryLots(
  query: Omit<LotsQuery, 'lowest_price_cents' | 'highest_price_cents'> & {
    lowest_price_cents: number | string | null
    highest_price_cents: number | string | null
  },
): Promise<Answer<LotsOut>> {
  return call((options) => readLots({ ...options, query: query as LotsQuery }))
}

/**
 * The lot with this number, as in its address, or null when there is none. For server components,
 * which pass on the cookies of the person asking.
 */
export async function getLot(apiUrl: string, cookie: string, number: string): Promise<LotOut | null> {
  const { data, response, error } = await readLot({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    path: { lot_number: Number(number) },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  // 422 is for what cannot be a lot number.
  if (response?.status === 404 || response?.status === 422) return null
  throw new Error(`The API did not give the lot: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}

/** The lot with this number, as the API shows it to the person asking. From the browser. */
export function findLot(number: number): Promise<Answer<LotOut>> {
  return call((options) => readLot({ ...options, path: { lot_number: number } }))
}
