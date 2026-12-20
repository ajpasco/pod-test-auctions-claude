import { createClient } from './generated/client/index.ts'
import { readLot, readLots } from './generated/sdk.gen.ts'
import type { LotOut, LotsOut } from './generated/types.gen.ts'

/** One page of the live lots. For server components, which pass on the cookies of the person asking. */
export async function getLots(apiUrl: string, cookie: string, page: number): Promise<LotsOut> {
  const { data, response, error } = await readLots({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    query: { page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  throw new Error(`The API did not give the lots: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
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
