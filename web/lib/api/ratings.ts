import { type Answer, call } from "./client.ts";
import { rate } from "./generated/sdk.gen.ts";
import type { RatingIn, RatingOut } from "./generated/types.gen.ts";

export type Rating = RatingOut;

/** The buyer's rating of the seller of a paid order, from the browser (REQ-9 AC1). */
export function postRating(
  orderId: number,
  rating: RatingIn,
  csrfToken: string,
): Promise<Answer<RatingOut>> {
  return call((options) =>
    rate({
      ...options,
      path: { order_id: orderId },
      body: rating,
      headers: { "X-CSRF-Token": csrfToken },
    }),
  );
}
