import { type Answer, call } from './client.ts'
import { createClient } from './generated/client/index.ts'
import { readReceipt, readSavedReceipts } from './generated/sdk.gen.ts'
import type { ReceiptOut, SavedReceiptOut } from './generated/types.gen.ts'

/** The bid a receipt code belongs to. From the browser. An unknown code's answer holds the API's
 * message (REQ-10 AC10). */
export function getReceipt(code: string): Promise<Answer<ReceiptOut>> {
  return call((options) => readReceipt({ ...options, path: { code } }))
}

/**
 * The signed-in person's own receipts, newest first, or null when nobody is signed in. For server
 * components, which pass on the cookies of the person asking.
 */
export async function getSavedReceipts(apiUrl: string, cookie: string): Promise<SavedReceiptOut[] | null> {
  const { data, response, error } = await readSavedReceipts({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data.receipts
  if (response?.status === 401) return null
  throw new Error(`The API did not give the receipts: ${response?.status ?? 'no answer'}`, { cause: error })
}
