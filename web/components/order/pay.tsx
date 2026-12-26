"use client";

import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button } from "@/components/button/button";
import { Message } from "@/components/message/message";
import type { Order } from "@/lib/api/orders";
import { checkPayment, startPayment } from "@/lib/api/payments";
import { formatPrice } from "@/lib/format";
import styles from "./order.module.css";

/** How long to wait between asks while Stripe has not given the result. */
const AGAIN_MS = 2_000;

export const didNotGoThrough = "The payment didn’t go through. Try again.";

/** The API's own message while the Stripe key points to another account (REQ-8 AC10). */
export const paymentsStopped =
  "Payments are stopped because the app's payment account changed. The team has been told. This order won't turn" +
  " Unpaid while payments are stopped, and your time to pay moves on by the length of the stop.";

/** Where the buyer is with paying: back from the provider's page, or not. */
export type Payment = "confirming" | "failed" | "waiting";

/**
 * Asks the API for the result while the buyer is back from the provider's page (REQ-8 AC6). Paid
 * reloads the order, which then says Paid. Anything else leaves it waiting, with the message
 * (AC7). The address loses its `payment` part, so a reload does not ask again.
 */
export function usePayment(
  orderId: number,
  returned: boolean,
  csrfToken: string,
) {
  const router = useRouter();
  const path = usePathname();
  const [payment, setPayment] = useState<Payment>(
    returned ? "confirming" : "waiting",
  );
  const [problem, setProblem] = useState<string>();

  useEffect(() => {
    if (!returned) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const ask = async () => {
      const answer = await checkPayment(orderId, csrfToken);
      if (stopped) return;
      if (answer.ok && answer.data.state === "confirming") {
        timer = setTimeout(ask, AGAIN_MS);
        return;
      }
      router.replace(path, { scroll: false });
      if (answer.ok && answer.data.state === "paid") {
        router.refresh();
        return;
      }
      setPayment("failed");
      setProblem(answer.ok ? didNotGoThrough : answer.message);
    };
    void ask();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [orderId, returned, csrfToken, router, path]);

  return { payment, problem, setProblem };
}

/** Pay, which opens the provider's page. A refusal or a failed call shows its message here. */
export function PayButton({
  order,
  csrfToken,
  problem,
  onProblem,
}: {
  order: Order;
  csrfToken: string;
  problem?: string;
  onProblem: (message: string) => void;
}) {
  const [busy, setBusy] = useState(false);

  async function pay() {
    setBusy(true);
    const answer = await startPayment(order.id, csrfToken);
    if (answer.ok) {
      window.location.assign(answer.data.url);
      return;
    }
    onProblem(answer.message);
    setBusy(false);
  }

  return (
    <>
      {problem && (
        <div className={styles.notice}>
          <Message kind="bad">{problem}</Message>
        </div>
      )}
      <div className={styles.actions}>
        <Button kind="primary" wide busy={busy} onClick={pay}>
          Pay {formatPrice(order.final_price_cents)}
        </Button>
      </div>
    </>
  );
}

/** While the provider has not given the result (docs/mockup.html#b-confirming). */
export function Confirming({ order }: { order: Order }) {
  return (
    <>
      <p className={styles.sub}>
        Final price {formatPrice(order.final_price_cents)}
      </p>
      <p className={styles.confirming} role="status">
        <span className={styles.spinner} aria-hidden="true" />
        Confirming your payment
      </p>
    </>
  );
}
