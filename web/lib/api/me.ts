import { createClient } from './generated/client/index.ts'
import { readMe } from './generated/sdk.gen.ts'
import type { MeOut } from './generated/types.gen.ts'

/**
 * The signed-in account, or null when nobody is signed in. For server components, which pass on
 * the cookies of the person asking.
 */
export async function getMe(apiUrl: string, cookie: string): Promise<MeOut | null> {
  const client = createClient({ baseUrl: apiUrl })
  const { data, response, error } = await readMe({
    client,
    headers: { cookie },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  if (response?.status === 401) return null
  throw new Error(`The API did not give the account: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
