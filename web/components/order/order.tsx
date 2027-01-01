"use client";

import { useState } from "react";
import { LocalTime, useLocalTime } from "@/components/admin-log/local-time";
import { ButtonLink } from "@/components/button/button";
import { Message } from "@/components/message/message";
import { Rated, RatingForm } from "@/components/rating-form/rating-form";
import { Tag } from "@/components/tag/tag";
import type { Order } from "@/lib/api/orders";
import { formatPrice } from "@/lib/format";
import styles from "./order.module.css";
import { Confirming, PayButton, paymentsStopped, usePayment } from "./pay";

type Status = Order["status"];

/**
 * Each status in words, because colour alone never shows it (REQ-14 AC7). Paid and Awaiting
 * payment have an icon too; Unpaid is the word alone, as b-unpaid and s-order-unpaid draw it
 * (BUG-280).
 */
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
  unpaid: <Tag kind="bad">Unpaid</Tag>,
} satisfies Record<Status, unknown>;

/**
 * An order as its buyer or its seller sees it (REQ-8 AC1, AC3, AC6). Only the seller's has the fee
 * and the amount owed, because only the seller's answer from the API holds them (AC8).
 */
export function OrderView({
  order,
  returned = false,
  csrfToken,
}: {
  order: Order;
  /** The buyer is back from the provider's payment page. */
  returned?: boolean;
  csrfToken: string;
}) {
  const { payment, problem, setProblem } = usePayment(
    order.id,
    returned && order.role === "buyer" && order.status === "awaiting_payment",
    csrfToken,
  );
  // Once paid, the reloaded order says so.
  const confirming =
    payment === "confirming" && order.status === "awaiting_payment";
  return (
    <div className={styles.narrow}>
      {/* The photo stays while confirming and after a failure (BUG-3). The mockup's Paid and
          Unpaid orders draw none (BUG-172). */}
      {order.role === "buyer" && order.status === "awaiting_payment" && (
        <img
          className={styles.photo}
          src={order.photo.medium_url}
          alt={`Photo of ${order.title}`}
        />
      )}
      {!confirming && tags[order.status]}
      <h1 className={styles.title}>{order.title}</h1>
      {order.role === "seller" ? (
        <Seller order={order} />
      ) : confirming ? (
        <Confirming order={order} />
      ) : (
        <Buyer
          order={order}
          failed={payment === "failed"}
          csrfToken={csrfToken}
          problem={problem}
          onProblem={setProblem}
        />
      )}
    </div>
  );
}

function Buyer({
  order,
  failed,
  csrfToken,
  problem,
  onProblem,
}: {
  order: Extract<Order, { role: "buyer" }>;
  /** The buyer came back from the provider's page without paying. */
  failed: boolean;
  csrfToken: string;
  problem?: string;
  onProblem: (message: string) => void;
}) {
  const price = formatPrice(order.final_price_cents);
  if (order.status === "paid" && order.paid_at) {
    return <Paid order={order} paidAt={order.paid_at} csrfToken={csrfToken} />;
  }
  if (order.status === "unpaid") {
    return (
      <div className={styles.notice}>
        <Message kind="bad" icon="clock">
          The 48 hours to pay ended on <LocalTime time={order.pay_by_at} />.
          This order can’t be paid now. Admins can see how many orders an
          account left unpaid.
        </Message>
      </div>
    );
  }
  if (failed && !order.payments_stopped) {
    // Back from a declined or abandoned payment: one line, the message and Pay
    // (docs/mockup.html#b-declined, BUG-221).
    return (
      <>
        <p className={styles.sub}>
          Final price {price} · pay by <LocalTime time={order.pay_by_at} />
        </p>
        <PayButton
          order={order}
          csrfToken={csrfToken}
          problem={problem}
          onProblem={onProblem}
        />
      </>
    );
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
      {order.payments_stopped ? (
        // The Stripe key points to another account: why, in place of Pay (REQ-8 AC10).
        <div className={styles.notice}>
          <Message kind="bad">{paymentsStopped}</Message>
        </div>
      ) : (
        <>
          {/* After a failure its message takes this place, so Pay stays in view (BUG-1). */}
          {!problem && (
            <div className={styles.notice}>
              <Message>
                Test mode: no real money moves. You’ll enter card details on the
                payment provider’s page, not here.
              </Message>
            </div>
          )}
          <PayButton
            order={order}
            csrfToken={csrfToken}
            problem={problem}
            onProblem={onProblem}
          />
        </>
      )}
    </>
  );
}

/**
 * When paid, the buyer can rate the seller once, unless the seller has deleted their account
 * (REQ-9 AC1). Once rated, the rating given takes the form's place, and the sentence about paying
 * goes, as docs/mockup.html#b-rated draws it.
 */
function Paid({
  order,
  paidAt,
  csrfToken,
}: {
  order: Extract<Order, { role: "buyer" }>;
  paidAt: string;
  csrfToken: string;
}) {
  const [rating, setRating] = useState(order.rating);
  if (rating)
    return <Rated sellerName={order.seller_name} stars={rating.stars} />;
  return (
    <>
      <p className={styles.sub}>
        You paid {formatPrice(order.final_price_cents)} on{" "}
        <LocalTime time={paidAt} />.
      </p>
      {/* A deleted seller can't be rated: the rating would be kept against the shared
          "Deleted user" (REQ-9 AC1, REQ-15 AC3; BUG-254). */}
      {!order.seller_deleted && (
        <RatingForm
          orderId={order.id}
          sellerName={order.seller_name}
          csrfToken={csrfToken}
          onRated={setRating}
        />
      )}
    </>
  );
}

function Seller({ order }: { order: Extract<Order, { role: "seller" }> }) {
  if (order.status === "unpaid") {
    // Nothing was paid, so nothing is owed: no price rows (docs/mockup.html#s-order-unpaid, BUG-170).
    return (
      <>
        <div className={styles.notice}>
          <Message>
            {order.buyer_name} didn’t pay within 48 hours. The order is closed,
            and you can list the item again.
          </Message>
        </div>
        <div className={styles.actions}>
          <ButtonLink href="/sell">Sell an item</ButtonLink>
        </div>
      </>
    );
  }
  return (
    <>
      <p className={styles.sub}>
        {order.status === "awaiting_payment" && (
          <>
            Bought by {order.buyer_name}, who has until{" "}
            <LocalTime time={order.pay_by_at} /> to pay.
          </>
        )}
        {order.status === "paid" && <>Bought by {order.buyer_name}</>}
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
      {order.status === "paid" && (
        <p className={styles.sub}>Test mode: nothing is paid out.</p>
      )}
    </>
  );
}

/** The day, with the hour under it. */
function PayBy({ time }: { time: string }) {
  const [day, hour] = useLocalTime(time).split(", ");
  return (
    <dd>
      <time dateTime={time}>
        <span className={styles.amount}>{day}</span>
        <span className={styles.hour}>{hour}</span>
      </time>
    </dd>
  );
}
