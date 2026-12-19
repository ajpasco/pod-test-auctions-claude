/** The browser's three settings, which the root layout writes on <html>. None is a secret. */
export function publicEnv() {
  const { apiHost = '', sentryDsn = '', releaseCommit = '' } = document.documentElement.dataset
  return { apiHost, sentryDsn, releaseCommit }
}
