import { createClient } from './generated/client/index.ts'
import { readOrder } from './generated/sdk.gen.ts'
import type { ReadOrderResponse } from './generated/types.gen.ts'

export type Order = ReadOrderResponse

/**
 * The order with this ID, as in its address: the order, 'not found' when it is none of this
 * person's, or 'sign in' for a visitor. For server components, which pass on the cookies of the
 * person asking.
 */
export async function getOrder(
  apiUrl: string,
  cookie: string,
  order: string,
): Promise<Order | 'not found' | 'sign in'> {
  const { data, response, error } = await readOrder({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie },
    path: { order_id: Number(order) },
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (data) return data
  if (response?.status === 401) return 'sign in'
  // 422 is for what cannot be an order ID.
  if (response?.status === 404 || response?.status === 422) return 'not found'
  throw new Error(`The API did not give the order: ${response?.status ?? 'no answer'}`, { cause: error })
}
