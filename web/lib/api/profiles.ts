import { createClient } from './generated/client/index.ts'
import { readProfile } from './generated/sdk.gen.ts'
import type { ProfileOut } from './generated/types.gen.ts'

interface Read {
  profile: ProfileOut
  /** When it was read, for the time left. */
  now: number
  /** The page of listings, of how many, and how many listings there are. */
  page: number
  pages: number
  total: number
}

/**
 * The public profile of the account with this ID, as in its address, with one page of its
 * listings, 24 a page, or null when there is no such account. The viewer's cookie lets an admin
 * see the unpaid count. The API reads anything that is not a page number as the first page. For
 * server components.
 */
export async function getProfile(
  apiUrl: string,
  cookie: string,
  account: string,
  page: number,
): Promise<Read | null> {
  const { data, response, error } = await readProfile({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    path: { account_id: Number(account) },
    query: { page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) {
    const total = data.total ?? data.listings.length
    return { profile: data, now: Date.now(), page: data.page ?? page, pages: data.pages ?? 1, total }
  }
  // 422 is for what cannot be an account ID.
  if (response?.status === 404 || response?.status === 422) return null
  throw new Error(`The API did not give the profile: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
