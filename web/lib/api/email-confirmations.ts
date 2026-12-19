import { createClient } from './generated/client/index.ts'
import { readEmailConfirmation } from './generated/sdk.gen.ts'

/**
 * The address the signed-in person's confirmation links go to. For server components, which pass
 * on the cookies of the person asking.
 */
export async function getConfirmationAddress(apiUrl: string, cookie: string): Promise<string> {
  const { data, response, error } = await readEmailConfirmation({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data.email
  throw new Error(`The API did not give the address: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
