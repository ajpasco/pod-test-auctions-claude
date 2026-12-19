import * as Sentry from '@sentry/nextjs'
import { publicEnv } from './lib/public-env'
import { dataCollection } from './lib/sentry-options'

function start() {
  const { sentryDsn, releaseCommit } = publicEnv()
  if (sentryDsn) Sentry.init({ dsn: sentryDsn, release: releaseCommit, dataCollection })
  return sentryDsn !== ''
}

// When a page fails on the server, the browser gets a bare <html> first, and the root layout adds
// the settings a moment later.
if (!start()) {
  const settings = new MutationObserver(() => {
    if (start()) settings.disconnect()
  })
  settings.observe(document.documentElement, { attributeFilter: ['data-sentry-dsn'] })
}

export const onRouterTransitionStart = Sentry.captureRouterTransitionStart
