import { type Answer, call } from './client.ts'
import { createClient } from './generated/client/index.ts'
import { readRatingsOfAccount, removeRating as callRemoveRating } from './generated/sdk.gen.ts'
import type { AdminRatingsOut } from './generated/types.gen.ts'

/**
 * A page of the ratings an account's profile counts, each with its writer, which only admins see
 * (D-24). For server components, which pass on the admin's cookies.
 */
export async function getAdminRatings(
  apiUrl: string,
  cookie: string,
  account: string,
  page: number,
): Promise<AdminRatingsOut> {
  const { data, response, error } = await readRatingsOfAccount({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    path: { account_id: Number(account) },
    query: { page },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  throw new Error(`The API did not give the ratings: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}

/** Removes a rating, from the browser. The reason goes into the admin log. */
export function removeRating(id: number, reason: string, csrfToken: string): Promise<Answer<null>> {
  return call(async (options) => {
    const { error, response } = await callRemoveRating({
      ...options,
      headers: { 'X-CSRF-Token': csrfToken },
      path: { rating_id: id },
      body: { reason },
    })
    // A 204 has no body, so its data is empty: it is still an answer.
    return { data: response?.status === 204 ? null : undefined, error, response }
  })
}
