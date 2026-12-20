import { createClient } from './generated/client/index.ts'
import { startDraft as callStartDraft } from './generated/sdk.gen.ts'
import type { DraftOut, ErrorOut } from './generated/types.gen.ts'

interface Asking {
  apiUrl: string
  /** The app's own address, which every change must come from. */
  origin: string
  cookie: string
  csrfToken: string
}

/**
 * The signed-in seller's draft, made if they have none, or the API's message when they may not
 * sell. For server components, which pass on the cookies of the person asking.
 */
export async function startDraft({ apiUrl, origin, cookie, csrfToken }: Asking): Promise<
  { draft: DraftOut } | { refusal: string }
> {
  const { data, response, error } = await callStartDraft({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie, origin, 'X-CSRF-Token': csrfToken },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return { draft: data }
  if (response?.status === 403) return { refusal: (error as ErrorOut).message }
  throw new Error(`The API did not give the draft: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
