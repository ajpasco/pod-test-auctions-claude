import { type Answer, call } from './client.ts'
import { checkPayment as check, startPayment as start } from './generated/sdk.gen.ts'
import type { CheckoutOut, PaymentOut } from './generated/types.gen.ts'

/** The address of the order's payment page on the provider's site, from the browser. */
export function startPayment(orderId: number, csrfToken: string): Promise<Answer<CheckoutOut>> {
  return call((options) => start({ ...options, path: { order_id: orderId }, headers: { 'X-CSRF-Token': csrfToken } }))
}

/** How the payment stands, once the buyer is back from the provider's page. */
export function checkPayment(orderId: number, csrfToken: string): Promise<Answer<PaymentOut>> {
  return call((options) => check({ ...options, path: { order_id: orderId }, headers: { 'X-CSRF-Token': csrfToken } }))
}
