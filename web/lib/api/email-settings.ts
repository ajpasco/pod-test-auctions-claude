import { createClient } from './generated/client/index.ts'
import { readEmailSettings } from './generated/sdk.gen.ts'
import type { EmailSettingsOut } from './generated/types.gen.ts'

/**
 * Which optional emails the signed-in person gets. For server components, which pass on the
 * cookies of the person asking.
 */
export async function getEmailSettings(apiUrl: string, cookie: string): Promise<EmailSettingsOut> {
  const { data, response, error } = await readEmailSettings({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  throw new Error(`The API did not give the email settings: ${response?.status ?? 'no answer'}`, {
    cause: error,
  })
}
