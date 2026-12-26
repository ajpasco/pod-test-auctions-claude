"use client";

import { type FormEvent, useId, useState } from "react";
import { Button } from "@/components/button/button";
import { Message } from "@/components/message/message";
import { ReasonDialog } from "@/components/reason-dialog/reason-dialog";
import { Tag } from "@/components/tag/tag";
import { changeAccount, findAccounts } from "@/lib/api/admin-accounts";
import type {
  AdminAccountOut,
  AdminAccountsOut,
} from "@/lib/api/generated/types.gen";
import styles from "./admin-accounts.module.css";

interface Props {
  /** Every account's first page. */
  found: AdminAccountsOut;
  /** The session's, for searching and changing. */
  csrfToken: string;
  /** The admin's own, who cannot suspend themselves. */
  accountId: number;
}

type Asking = { what: "suspend" | "restore"; account: AdminAccountOut };

/** Finds accounts by display name or email, and suspends or restores one with a reason (JRN-11).
 * The search is sent in a request's body, so it is never in an address. */
export function AdminAccounts({ found: first, csrfToken, accountId }: Props) {
  const searchId = useId();
  const [typed, setTyped] = useState("");
  const [searched, setSearched] = useState("");
  const [found, setFound] = useState(first);
  const [problem, setProblem] = useState<string>();
  const [asking, setAsking] = useState<Asking>();
  const [done, setDone] = useState<string>();

  async function show(search: string, page: number) {
    const answer = await findAccounts(search, page, csrfToken);
    setDone(undefined);
    if (!answer.ok) return setProblem(answer.message);
    setProblem(undefined);
    setSearched(search);
    setFound(answer.data);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    void show(typed, 1);
  }

  return (
    <div className={styles.middle}>
      <h1>Accounts</h1>
      <form className={styles.search} onSubmit={submit} role="search">
        <label htmlFor={searchId} className={styles.label}>
          Display name or email
        </label>
        <input
          id={searchId}
          className={styles.input}
          type="search"
          value={typed}
          onChange={(event) => setTyped(event.target.value)}
          autoComplete="off"
        />
      </form>
      {problem && <Message kind="bad">{problem}</Message>}
      {done && <Message kind="good">{done}</Message>}
      {found.accounts.length === 0 ? (
        <p className={styles.none}>
          {searched.trim()
            ? `No accounts match “${searched.trim()}”.`
            : "No accounts yet."}
        </p>
      ) : (
        <ul>
          {found.accounts.map((account) => (
            <li key={account.id} className={styles.row}>
              <div className={styles.who}>
                <span className={styles.avatar} aria-hidden="true">
                  {initials(account.display_name)}
                </span>
                <div className={styles.text}>
                  <h2>{account.display_name}</h2>
                  <p>{account.email}</p>
                </div>
              </div>
              <div className={styles.end}>
                {account.is_suspended ? (
                  <Tag kind="bad">Suspended</Tag>
                ) : (
                  <Tag kind="good">Active</Tag>
                )}
                {account.id === accountId ? (
                  <Tag>You</Tag>
                ) : account.is_suspended ? (
                  <Button
                    onClick={() => setAsking({ what: "restore", account })}
                  >
                    Restore
                  </Button>
                ) : (
                  <Button
                    kind="danger"
                    onClick={() => setAsking({ what: "suspend", account })}
                  >
                    Suspend
                  </Button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      {found.pages > 1 && (
        <nav className={styles.pager} aria-label="Pages">
          <Button
            disabled={found.page <= 1}
            onClick={() => void show(searched, found.page - 1)}
          >
            Previous
          </Button>
          <span>
            Page {found.page} of {found.pages}
          </span>
          <Button
            disabled={found.page >= found.pages}
            onClick={() => void show(searched, found.page + 1)}
          >
            Next
          </Button>
        </nav>
      )}
      {asking && (
        <ReasonDialog
          title={
            asking.what === "suspend"
              ? "Suspend this account?"
              : "Restore this account?"
          }
          hint="The admin log can’t be changed."
          confirm={
            asking.what === "suspend" ? "Suspend account" : "Restore account"
          }
          kind={asking.what === "suspend" ? "danger" : "primary"}
          keep="Close"
          send={(reason) =>
            changeAccount(asking.what, asking.account.id, reason, csrfToken)
          }
          onDone={(account) => {
            setAsking(undefined);
            setFound({
              ...found,
              accounts: found.accounts.map((shown) =>
                shown.id === account.id ? account : shown,
              ),
            });
            setDone(
              `${account.display_name} is ${account.is_suspended ? "suspended" : "restored"}.`,
            );
          }}
          onClose={() => setAsking(undefined)}
        >
          <p>
            {asking.what === "suspend"
              ? `${asking.account.display_name} won’t be able to bid, sell or rate. Bids already accepted stand, live listings continue, and scheduled listings are cancelled.`
              : `${asking.account.display_name} will be able to bid, sell and rate again.`}
          </p>
        </ReasonDialog>
      )}
    </div>
  );
}

function initials(name: string) {
  return name
    .split(" ")
    .slice(0, 2)
    .map((word) => word.charAt(0))
    .join("");
}
