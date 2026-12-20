import { createClient } from './generated/client/index.ts'
import { readAdminLog } from './generated/sdk.gen.ts'
import type { AdminLogOut } from './generated/types.gen.ts'

/** One page of the admin log. For server components, which pass on the admin's cookies. */
export async function getAdminLog(apiUrl: string, cookie: string, page: number): Promise<AdminLogOut> {
  const { data, response, error } = await readAdminLog({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    query: { page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  throw new Error(`The API did not give the admin log: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
