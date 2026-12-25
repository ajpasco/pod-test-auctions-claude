import type { Metadata } from "next";
import { headers } from "next/headers";
import { notFound } from "next/navigation";
import { AdminAccounts } from "@/components/admin-accounts/admin-accounts";
import { getAdminAccounts } from "@/lib/api/admin-accounts";
import { getSession } from "@/lib/api/session";
import { appOrigin, env } from "@/lib/env";

export const metadata: Metadata = { title: "Accounts · Lotline" };

/** Every account to start with. A search is sent from the browser, in a request's body, so that
 * no name or email is ever in this page's address. */
export default async function AdminAccountsPage() {
  const cookie = (await headers()).get("cookie") ?? "";
  const session = await getSession(env().API_INTERNAL_URL, cookie);
  // The layout does not run again when a link leads here from another admin page.
  if (!session?.is_admin) notFound();
  const found = await getAdminAccounts({
    apiUrl: env().API_INTERNAL_URL,
    origin: appOrigin(),
    cookie,
    csrfToken: session.csrf_token,
  });
  return (
    <main>
      <AdminAccounts
        found={found}
        csrfToken={session.csrf_token}
        accountId={session.account_id}
      />
    </main>
  );
}
