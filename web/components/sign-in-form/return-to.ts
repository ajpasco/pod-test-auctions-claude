/**
 * Where to go after signing in: the page in the sign-in address's `next`, when it is one of this
 * site's own, and otherwise the browse page (REQ-7 AC4, JRN-5 step 2).
 */
export function returnTo(next: string | string[] | undefined): string {
  if (typeof next !== 'string' || !next.startsWith('/')) return '/'
  // A browser reads `//other.example` and `/\other.example` as another site, and drops tabs and
  // line breaks first, so the address is read the way a browser reads it.
  const here = 'http://here.invalid'
  let url: URL
  try {
    url = new URL(next, here)
  } catch {
    return '/'
  }
  if (url.origin !== here) return '/'
  return `${url.pathname}${url.search}${url.hash}`
}

/** The sign-in page's address, asking it to come back to `path` afterwards. */
export function signInFor(path: string): string {
  return `/sign-in?next=${encodeURIComponent(path)}`
}
