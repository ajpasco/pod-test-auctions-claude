'use client'

import { LocalTime, useLocalTime } from '@/components/admin-log/local-time'
import { Message } from '@/components/message/message'
import { Tag } from '@/components/tag/tag'
import type { Order } from '@/lib/api/orders'
import { formatPrice } from '@/lib/format'
import styles from './order.module.css'

type Status = Order['status']

/** Each status in words, with an icon, because colour alone never shows it (REQ-14 AC7). */
const tags = {
  awaiting_payment: (
    <Tag kind="warning" icon="clock">
      Awaiting payment
    </Tag>
  ),
  paid: (
    <Tag kind="good" icon="check">
      Paid
    </Tag>
  ),
  unpaid: (
    <Tag kind="bad" icon="x">
      Unpaid
    </Tag>
  ),
} satisfies Record<Status, unknown>

/**
 * An order as its buyer or its seller sees it (REQ-8 AC1, AC3, AC6). Only the seller's has the fee
 * and the amount owed, because only the seller's answer from the API holds them (AC8).
 */
export function OrderView({ order }: { order: Order }) {
  return (
    <div className={styles.narrow}>
      {order.role === 'buyer' && (
        <img className={styles.photo} src={order.photo.medium_url} alt={`Photo of ${order.title}`} />
      )}
      {tags[order.status]}
      <h1 className={styles.title}>{order.title}</h1>
      {order.role === 'buyer' ? <Buyer order={order} /> : <Seller order={order} />}
    </div>
  )
}

function Buyer({ order }: { order: Extract<Order, { role: 'buyer' }> }) {
  const price = formatPrice(order.final_price_cents)
  if (order.status === 'paid' && order.paid_at) {
    return (
      <p className={styles.sub}>
        You paid {price} on <LocalTime time={order.paid_at} />.
      </p>
    )
  }
  if (order.status === 'unpaid') {
    return (
      <div className={styles.notice}>
        <Message kind="bad" icon="clock">
          The 48 hours to pay ended on <LocalTime time={order.pay_by_at} />. This order can’t be paid now, and admins
          can see it.
        </Message>
      </div>
    )
  }
  return (
    <>
      <p className={styles.sub}>Sold by {order.seller_name}</p>
      <dl className={styles.big}>
        <div>
          <dt>Final price</dt>
          <dd className={styles.amount}>{price}</dd>
        </div>
        <div>
          <dt>Pay by</dt>
          <PayBy time={order.pay_by_at} />
        </div>
      </dl>
      {/* STR-44 puts Pay under this notice, so the photo stays small enough to keep it in view. */}
      <div className={styles.notice}>
        <Message>
          Test mode: no real money moves. You’ll enter card details on the payment provider’s page, not here.
        </Message>
      </div>
    </>
  )
}

function Seller({ order }: { order: Extract<Order, { role: 'seller' }> }) {
  return (
    <>
      <p className={styles.sub}>
        {order.status === 'awaiting_payment' && (
          <>
            Bought by {order.buyer_name}, who has until <LocalTime time={order.pay_by_at} /> to pay.
          </>
        )}
        {order.status === 'paid' && <>Bought by {order.buyer_name}</>}
        {order.status === 'unpaid' && (
          <>
            {order.buyer_name} didn’t pay by <LocalTime time={order.pay_by_at} />.
          </>
        )}
      </p>
      <dl className={styles.terms}>
        <div>
          <dt>Final price</dt>
          <dd>{formatPrice(order.final_price_cents)}</dd>
        </div>
        <div>
          <dt>Seller fee (5%)</dt>
          <dd>{formatPrice(order.fee_cents)}</dd>
        </div>
        <div>
          <dt>Owed to you</dt>
          <dd>{formatPrice(order.seller_amount_cents)}</dd>
        </div>
      </dl>
      {order.status === 'paid' && <p className={styles.sub}>Test mode: nothing is paid out.</p>}
    </>
  )
}

/** The day, with the hour under it. */
function PayBy({ time }: { time: string }) {
  const [day, hour] = useLocalTime(time).split(', ')
  return (
    <dd>
      <time dateTime={time}>
        <span className={styles.amount}>{day}</span>
        <span className={styles.hour}>{hour}</span>
      </time>
    </dd>
  )
}
