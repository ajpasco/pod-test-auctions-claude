import { createClient } from './generated/client/index.ts'
import { checkPasswordReset } from './generated/sdk.gen.ts'

/**
 * Whether a reset link can still be used. For server components, which send the app's own
 * `origin` as a browser would.
 */
export async function isResetLinkOpen(
  apiUrl: string,
  origin: string,
  token: string,
): Promise<boolean> {
  const { response, error } = await checkPasswordReset({
    client: createClient({ baseUrl: apiUrl }),
    headers: { origin },
    body: { token },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (response?.ok) return true
  // 422 is for a token too long to be one of the app's.
  if (response?.status === 410 || response?.status === 422) return false
  throw new Error(`The API did not check the reset link: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
