import { createClient } from './generated/client/index.ts'
import { readFeatured } from './generated/sdk.gen.ts'
import type { FeaturedOut } from './generated/types.gen.ts'

/**
 * The live lots with the most bids, for the browse page's banner. For server components, which
 * pass on the cookies of the person asking.
 */
export async function getFeatured(apiUrl: string, cookie: string): Promise<FeaturedOut> {
  const { data, response, error } = await readFeatured({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  throw new Error(`The API did not give the featured lots: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
