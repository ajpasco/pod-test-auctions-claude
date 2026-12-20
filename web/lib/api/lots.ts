import { createClient } from './generated/client/index.ts'
import { readLots } from './generated/sdk.gen.ts'
import type { LotsOut } from './generated/types.gen.ts'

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
