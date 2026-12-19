import { cache } from 'react'
import { createClient } from './generated/client/index.ts'
import { readSession } from './generated/sdk.gen.ts'
import type { SessionOut } from './generated/types.gen.ts'

/**
 * Who is signed in, for the menus, or null when nobody is. For server components, which pass on
 * the cookies of the person asking. Asking again during one request makes no second call.
 */
export const getSession = cache(
  async (apiUrl: string, cookie: string): Promise<SessionOut | null> => {
    const { data, response, error } = await readSession({
      client: createClient({ baseUrl: apiUrl }),
      headers: { cookie },
      cache: 'no-store',
      signal: AbortSignal.timeout(10_000),
    })
    if (data) return data
    if (response?.status === 401) return null
    throw new Error(`The API did not give the session: ${response?.status ?? 'no answer'}`, {
      cause: error,
    })
  },
)
