import { call } from './client.ts'
import { makeLiveTicket } from './generated/sdk.gen.ts'

/**
 * A ticket that tells the live connection who is watching, for one minute and once. Null when
 * none could be made: the page then gets the public updates only.
 */
export async function liveTicket(csrfToken: string): Promise<string | null> {
  const answer = await call((options) =>
    makeLiveTicket({ ...options, headers: { 'X-CSRF-Token': csrfToken } }),
  )
  return answer.ok ? answer.data.ticket : null
}
