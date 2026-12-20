import { type Answer, call } from './client.ts'
import { createClient } from './generated/client/index.ts'
import {
  publishDraft as callPublishDraft,
  saveDraft as callSaveDraft,
  startDraft as callStartDraft,
} from './generated/sdk.gen.ts'
import type { DraftIn, DraftOut, ErrorOut, PublishedOut } from './generated/types.gen.ts'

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

/**
 * Saves a draft from the browser. The API refuses a whole draft for one wrong field, so the draft
 * is then saved with those fields as they were in `last`, the draft as it was last saved. `wrong`
 * has the message for each of them.
 */
export async function saveDraft(
  listingId: number,
  csrfToken: string,
  draft: DraftIn,
  last: DraftIn,
): Promise<{ answer: Answer<DraftOut>; wrong: Record<string, string> }> {
  const send = (body: DraftIn) =>
    call((options) =>
      callSaveDraft({
        ...options,
        headers: { 'X-CSRF-Token': csrfToken },
        path: { listing_id: listingId },
        body,
      }),
    )
  const answer = await send(draft)
  if (answer.ok) return { answer, wrong: {} }
  const wrong = Object.fromEntries(Object.entries(answer.fields).filter(([name]) => name in draft))
  const names = Object.keys(wrong) as (keyof DraftIn)[]
  if (names.length === 0) return { answer, wrong }
  const rest = { ...draft, ...Object.fromEntries(names.map((name) => [name, last[name]])) }
  return { answer: await send(rest), wrong }
}

/** Publishes a draft from the browser. Trying again after no answer gives the same lot. */
export function publishDraft(listingId: number, csrfToken: string): Promise<Answer<PublishedOut>> {
  return call((options) =>
    callPublishDraft({
      ...options,
      headers: { 'X-CSRF-Token': csrfToken },
      path: { listing_id: listingId },
    }),
  )
}
