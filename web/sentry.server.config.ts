import * as Sentry from '@sentry/nextjs'
import { env } from './lib/env'
import { dataCollection } from './lib/sentry-options'

const { SENTRY_DSN_WEB, RELEASE_COMMIT } = env()

Sentry.init({ dsn: SENTRY_DSN_WEB, release: RELEASE_COMMIT, dataCollection })
