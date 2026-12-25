import { type Answer, call } from "./client.ts";
import { createClient } from "./generated/client/index.ts";
import {
  findAccounts as callFindAccounts,
  restoreAccount as callRestoreAccount,
  suspendAccount as callSuspendAccount,
} from "./generated/sdk.gen.ts";
import type {
  AdminAccountOut,
  AdminAccountsOut,
} from "./generated/types.gen.ts";

interface Asking {
  apiUrl: string;
  /** The app's own address, which every change must come from. The search is a POST. */
  origin: string;
  cookie: string;
  csrfToken: string;
}

/** The first page of every account, for the page's server component, which passes on the
 * admin's cookies. */
export async function getAdminAccounts({
  apiUrl,
  origin,
  cookie,
  csrfToken,
}: Asking): Promise<AdminAccountsOut> {
  const { data, response, error } = await callFindAccounts({
    client: createClient({ baseUrl: apiUrl }),
    headers: { cookie, origin, "X-CSRF-Token": csrfToken },
    body: { search: "", page: 1 },
    cache: "no-store",
    signal: AbortSignal.timeout(10_000),
  });
  if (data) return data;
  throw new Error(
    `The API did not give the accounts: ${response?.status ?? "no answer"}`,
    {
      cause: error,
    },
  );
}

/** Accounts whose display name or email holds `search`, from the browser. The term goes in the
 * request's body, never its address, because addresses are logged (rules/fastapi.md rule 23). */
export function findAccounts(
  search: string,
  page: number,
  csrfToken: string,
): Promise<Answer<AdminAccountsOut>> {
  return call((options) =>
    callFindAccounts({
      ...options,
      headers: { "X-CSRF-Token": csrfToken },
      body: { search, page },
    }),
  );
}

/** Suspends or restores an account, from the browser. The reason goes into the admin log. */
export function changeAccount(
  what: "suspend" | "restore",
  id: number,
  reason: string,
  csrfToken: string,
): Promise<Answer<AdminAccountOut>> {
  const send = what === "suspend" ? callSuspendAccount : callRestoreAccount;
  return call((options) =>
    send({
      ...options,
      headers: { "X-CSRF-Token": csrfToken },
      path: { account_id: id },
      body: { reason },
    }),
  );
}
