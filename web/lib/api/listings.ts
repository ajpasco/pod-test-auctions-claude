import { type Answer, call } from './client.ts'
import { createClient } from './generated/client/index.ts'
import {
  cancelListing as callCancelListing,
  readListing as callReadListing,
  saveListing as callSaveListing,
} from './generated/sdk.gen.ts'
import type { ListingIn, ListingOut } from './generated/types.gen.ts'

/**
 * The signed-in seller's own published listing, or null when they have none with this ID. For
 * server components, which pass on the cookies of the person asking.
 */
export async function getListing(
  apiUrl: string,
  cookie: string,
  id: string,
): Promise<ListingOut | null> {
  const { data, response, error } = await callReadListing({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    path: { listing_id: Number(id) },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  // 422 is for what cannot be an ID.
  if (response?.status === 404 || response?.status === 422) return null
  throw new Error(`The API did not give the listing: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}

/** Reads the listing again from the browser. */
export function readListing(id: number): Promise<Answer<ListingOut>> {
  return call((options) => callReadListing({ ...options, path: { listing_id: id } }))
}

/** Saves an edit from the browser. The API refuses it after the first bid. */
export function saveListing(
  id: number,
  csrfToken: string,
  listing: ListingIn,
): Promise<Answer<ListingOut>> {
  return call((options) =>
    callSaveListing({
      ...options,
      headers: { 'X-CSRF-Token': csrfToken },
      path: { listing_id: id },
      body: listing,
    }),
  )
}

/** Cancels a listing for good, from the browser. The API refuses it after the first bid. */
export function cancelListing(id: number, csrfToken: string): Promise<Answer<null>> {
  return call(async (options) => {
    const { error, response } = await callCancelListing({
      ...options,
      headers: { 'X-CSRF-Token': csrfToken },
      path: { listing_id: id },
    })
    // A 204 has no body, so its data is empty: it is still an answer.
    return { error, response, data: response?.ok ? null : undefined }
  })
}
