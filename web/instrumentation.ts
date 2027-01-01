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

/** Reports an error in a page to the log and to Sentry, with no query or cookie. The line
 * carries the signed-in user's ID once getSession has read it for this request. */
export const onRequestError: Instrumentation.onRequestError = async (error, request, context) => {
  const { log, userOf } = await import('./lib/log.ts')
  const requestId = request.headers['x-request-id']
  log('error', [error], {
    request_id: requestId,
    user_id: await userOf(requestId),
    method: request.method,
    path: request.path.split('?')[0],
  })
  Sentry.captureRequestError(error, request, context)
}
