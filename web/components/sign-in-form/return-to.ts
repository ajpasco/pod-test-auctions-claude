/**
 * Where to go after signing in: the page in the sign-in address's `next`, when it is one of the
 * pages that send people to sign in and back (an order or Settings), and otherwise the browse page
 * (REQ-7 AC4, JRN-5 step 2).
 */
export function returnTo(next: string | string[] | undefined): string {
  if (typeof next !== 'string' || !next.startsWith('/')) return '/'
  // The address is read the way a browser reads it: tabs and line breaks dropped, `\` as `/` and
  // dot segments resolved, so only the path the browser would open is compared.
  const here = 'http://here.invalid'
  let url: URL
  try {
    url = new URL(next, here)
  } catch {
    return '/'
  }
  if (url.origin !== here) return '/'
  if (url.pathname !== '/settings' && !/^\/orders\/[^/]+$/.test(url.pathname)) return '/'
  return `${url.pathname}${url.search}${url.hash}`
}

/** The sign-in page's address, asking it to come back to `path` afterwards. */
export function signInFor(path: string): string {
  return `/sign-in?next=${encodeURIComponent(path)}`
}
