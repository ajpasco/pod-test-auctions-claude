import { createClient } from './generated/client/index.ts'
import { readProfile } from './generated/sdk.gen.ts'
import type { ProfileOut } from './generated/types.gen.ts'

/**
 * The public profile of the account with this ID, as in its address, or null when there is none.
 * The viewer's cookie lets an admin see the unpaid count. For server components.
 */
export async function getProfile(
  apiUrl: string,
  cookie: string,
  account: string,
): Promise<ProfileOut | null> {
  const { data, response, error } = await readProfile({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    path: { account_id: Number(account) },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  // 422 is for what cannot be an account ID.
  if (response?.status === 404 || response?.status === 422) return null
  throw new Error(`The API did not give the profile: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
