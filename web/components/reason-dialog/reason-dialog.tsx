"use client";

import { type FormEvent, type ReactNode, useState } from "react";
import { Button } from "@/components/button/button";
import { Dialog } from "@/components/dialog/dialog";
import { TextArea } from "@/components/field/field";
import { Message } from "@/components/message/message";
import type { Answer } from "@/lib/api/client";
import styles from "./reason-dialog.module.css";

interface Props<Data> {
  title: string;
  /** What will happen. */
  children: ReactNode;
  /** Where the reason goes, said before the shared words about names and emails. */
  hint: string;
  /** The button that does it. */
  confirm: string;
  /** Danger for what takes something away, primary for what gives it back. */
  kind?: "primary" | "danger";
  /** The button that keeps things as they are. */
  keep: string;
  /** Sends the reason. The dialog stays open, keeping what was typed, until it is done. */
  send: (reason: string) => Promise<Answer<Data>>;
  onDone: (data: Data) => void;
  onClose: () => void;
}

/**
 * Asks for an admin's reason, which is kept for good, so it says to leave out names and emails
 * (REQ-11 AC1, AC3). The API's message shows beside the field.
 */
export function ReasonDialog<Data>({
  title,
  children,
  hint,
  confirm,
  kind = "danger",
  keep,
  send,
  onDone,
  onClose,
}: Props<Data>) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [answer, setAnswer] = useState<Answer<Data>>();
  const fieldError = answer?.ok === false ? answer.fields.reason : undefined;

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setAnswer(undefined);
    const sent = await send(reason);
    setBusy(false);
    if (sent.ok) onDone(sent.data);
    else setAnswer(sent);
  }

  return (
    // Its own button and Escape close it, so it has no close (X) button, as drawn (BUG-222).
    <Dialog title={title} closeButton={false} onClose={onClose}>
      <div className={styles.what}>{children}</div>
      <form onSubmit={submit} noValidate>
        <TextArea
          label="Reason"
          rows={3}
          // It stays after an error, as the mockup's a-remove draws it (BUG-228).
          lastingHint={`${hint} Leave out names and emails.`}
          error={fieldError}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
        {answer?.ok === false && !fieldError && (
          <Message kind="bad">{answer.message}</Message>
        )}
        <div className={styles.actions}>
          <Button type="submit" kind={kind} busy={busy}>
            {confirm}
          </Button>
          <Button onClick={onClose}>{keep}</Button>
        </div>
      </form>
    </Dialog>
  );
}
