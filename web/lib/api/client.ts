import { failed } from '../messages.ts'
import type { FieldErrorsOut } from './generated/types.gen.ts'

/** What came back: the data, or the message to show and the one for each wrong field. */
export type Answer<Data> =
  | { ok: true; data: Data }
  | { ok: false; code?: string; message: string; fields: Record<string, string> }

interface Result<Data> {
  data?: Data
  error?: unknown
  response?: Response
}

/**
 * Makes a call from the browser: `await call((options) => placeBid({ ...options, body }))`.
 *
 * It never throws. When the API refuses, the answer holds the API's own message. When the call
 * fails, or has no whole answer in 10 seconds, it holds the shared one. Keep what was typed in
 * the form either way: send from `onSubmit`, because React empties a form sent by `action`.
 */
export async function call<Data>(
  send: (options: { signal: AbortSignal }) => Promise<Result<Data>>,
): Promise<Answer<Data>> {
  const { data, error, response } = await send({ signal: AbortSignal.timeout(10_000) })
  if (data !== undefined) return { ok: true, data }
  // An answer that broke off can have a response too. Its error is the browser's, not the API's.
  const refusal = error instanceof Error ? undefined : (error as Partial<FieldErrorsOut> | undefined)
  if (response && response.status < 500 && typeof refusal?.message === 'string') {
    return { ok: false, code: refusal.code, message: refusal.message, fields: refusal.fields ?? {} }
  }
  return { ok: false, message: failed, fields: {} }
}
