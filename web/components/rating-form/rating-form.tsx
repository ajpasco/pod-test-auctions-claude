"use client";

import { type FormEvent, useId, useRef, useState } from "react";
import { Button } from "@/components/button/button";
import { TextArea } from "@/components/field/field";
import { Icon } from "@/components/icon/icon";
import { Message } from "@/components/message/message";
import { postRating, type Rating } from "@/lib/api/ratings";
import styles from "./rating-form.module.css";

const choices = [1, 2, 3, 4, 5] as const;

export const starWords = (stars: number) =>
  `${stars} ${stars === 1 ? "star" : "stars"}`;

/**
 * The buyer's rating of the seller: 1 to 5 stars and a comment if they like (REQ-9 AC1,
 * docs/mockup.html#b-paid). The API checks both and gives each message, which shows beside its
 * field while what was typed stays (#b-rate-error). One rating is sent at a time, so a double
 * click posts one.
 */
export function RatingForm({
  orderId,
  sellerName,
  csrfToken,
  onRated,
}: {
  orderId: number;
  sellerName: string;
  csrfToken: string;
  onRated: (rating: Rating) => void;
}) {
  const [stars, setStars] = useState<number>();
  const [comment, setComment] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [problem, setProblem] = useState<string>();
  const [busy, setBusy] = useState(false);
  const sending = useRef(false);
  const id = useId();
  const starsError = fields.stars;

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (sending.current) return;
    sending.current = true;
    setBusy(true);
    // No choice is sent as 0, which the API refuses with its message for the stars.
    const answer = await postRating(
      orderId,
      { stars: stars ?? 0, comment },
      csrfToken,
    );
    sending.current = false;
    setBusy(false);
    if (answer.ok) {
      onRated(answer.data);
      return;
    }
    setFields(answer.fields);
    setProblem(
      answer.fields.stars || answer.fields.comment ? undefined : answer.message,
    );
  }

  function choose(chosen: number) {
    setStars(chosen);
    setFields((current) =>
      Object.fromEntries(
        Object.entries(current).filter(([name]) => name !== "stars"),
      ),
    );
  }

  return (
    <form onSubmit={send} noValidate>
      <fieldset
        className={styles.stars}
        aria-describedby={starsError ? `${id}-stars` : undefined}
      >
        <legend className={styles.legend}>Rate {sellerName}</legend>
        <div className={styles.row}>
          {choices.map((choice) => (
            <label
              key={choice}
              className={
                stars !== undefined && choice <= stars ? styles.on : styles.star
              }
            >
              <input
                type="radio"
                name={`${id}-stars`}
                value={choice}
                checked={stars === choice}
                onChange={() => choose(choice)}
                aria-label={starWords(choice)}
              />
              <Icon name="star" />
            </label>
          ))}
        </div>
      </fieldset>
      {starsError && (
        <p id={`${id}-stars`} className={styles.error}>
          <Icon name="warn" />
          {starsError}
        </p>
      )}
      <TextArea
        label="Comment (optional)"
        hint="Up to 500 characters. Ratings are public and can’t be changed."
        rows={3}
        value={comment}
        onChange={(event) => setComment(event.target.value)}
        error={fields.comment}
      />
      {problem && (
        <div className={styles.notice}>
          <Message kind="bad">{problem}</Message>
        </div>
      )}
      <div className={styles.actions}>
        <Button type="submit" kind="primary" busy={busy}>
          Post rating
        </Button>
      </div>
    </form>
  );
}

/** The rating given, in place of the form (docs/mockup.html#b-rated). */
export function Rated({
  sellerName,
  stars,
}: {
  sellerName: string;
  stars: number;
}) {
  return (
    <div className={styles.notice}>
      <Message kind="good">
        You rated {sellerName} {starWords(stars)}.
      </Message>
    </div>
  );
}
