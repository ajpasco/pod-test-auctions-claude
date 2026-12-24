import { type Answer, call } from './client.ts'
import { createClient } from './generated/client/index.ts'
import { findListings, removeListing as callRemoveListing } from './generated/sdk.gen.ts'
import type { AdminListingOut, AdminListingsOut } from './generated/types.gen.ts'

/** Listings whose title holds `search`, or whose lot number it is. For server components, which
 * pass on the admin's cookies. */
export async function getAdminListings(
  apiUrl: string,
  cookie: string,
  search: string,
  page: number,
): Promise<AdminListingsOut> {
  const { data, response, error } = await findListings({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    query: { search, page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  throw new Error(`The API did not give the listings: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}

/** Removes a listing for good, from the browser. The reason goes only into the admin log. */
export function removeListing(
  id: number,
  reason: string,
  csrfToken: string,
): Promise<Answer<AdminListingOut>> {
  return call((options) =>
    callRemoveListing({
      ...options,
      headers: { 'X-CSRF-Token': csrfToken },
      path: { listing_id: id },
      body: { reason },
    }),
  )
}
