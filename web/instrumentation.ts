import * as Sentry from '@sentry/nextjs'
import type { Instrumentation } from 'next'

/** Runs once, before the server takes its first request. */
export async function register() {
  const { logConsoleAsJson } = await import('./lib/log')
  logConsoleAsJson()
  const { requireSettings } = await import('./lib/env')
  requireSettings()
  await import('./sentry.server.config')
}

/** Reports an error in a page to the log and to Sentry, with no query or cookie. */
export const onRequestError: Instrumentation.onRequestError = async (error, request, context) => {
  const { log } = await import('./lib/log')
  log('error', [error], {
    request_id: request.headers['x-request-id'],
    method: request.method,
    path: request.path.split('?')[0],
  })
  Sentry.captureRequestError(error, request, context)
}
