import { type Answer, call } from './client.ts'
import { markNoticesSeen, readNotices } from './generated/sdk.gen.ts'
import type { NoticesOut } from './generated/types.gen.ts'

/** The signed-in person's 20 newest notices, and whether one is new, read from the browser. */
export function readNoticesNow(): Promise<Answer<NoticesOut>> {
  return call((options) => readNotices(options))
}

/** Marks every notice up to `id`, the newest the panel shows, as seen (REQ-23 AC6). */
export function markSeen(id: number, csrfToken: string): Promise<Answer<unknown>> {
  return call(async (options) => {
    const result = await markNoticesSeen({ ...options, body: { id }, headers: { 'X-CSRF-Token': csrfToken } })
    // A 204 has no body, so its data is empty: it is still an answer.
    return result.response?.ok ? { ...result, data: null } : result
  })
}
