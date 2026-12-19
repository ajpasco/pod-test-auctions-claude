import { type NextRequest, NextResponse } from 'next/server'
import { env, isDevelopment, localServices } from './lib/env'

/** Passes /api to the API and sets the security headers. The API makes every access decision. */
export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl
  const nonce = Buffer.from(crypto.randomUUID()).toString('base64')
  const policy = contentSecurityPolicy(nonce)

  const headers = new Headers(request.headers)
  headers.set('X-Request-ID', crypto.randomUUID())
  // Next.js reads the nonce from here and puts it on its own scripts.
  headers.set('Content-Security-Policy', policy)

  const toApi = pathname === '/api' || pathname.startsWith('/api/')
  const response = toApi
    ? NextResponse.rewrite(new URL(pathname + search, env().API_INTERNAL_URL), {
        request: { headers },
      })
    : NextResponse.next({ request: { headers } })

  response.headers.set('Content-Security-Policy', policy)
  response.headers.set('Strict-Transport-Security', 'max-age=63072000; includeSubDomains')
  response.headers.set('X-Content-Type-Options', 'nosniff')
  // Only the site's own address, so a link's token never leaves in a Referer header.
  response.headers.set('Referrer-Policy', 'strict-origin')
  return response
}

function contentSecurityPolicy(nonce: string) {
  const { API_HOST, SENTRY_DSN_WEB } = env()
  const local = localServices()
  const connect = [
    "'self'",
    // Live updates, photo uploads and error reports go straight from the browser.
    local ? `ws://${API_HOST}` : `wss://${API_HOST}`,
    local ?? 'https://*.r2.cloudflarestorage.com',
    new URL(SENTRY_DSN_WEB).origin,
  ]
  return [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${isDevelopment ? " 'unsafe-eval'" : ''}`,
    `style-src 'self' ${isDevelopment ? "'unsafe-inline'" : `'nonce-${nonce}'`}`,
    // Photos come from the public bucket's own domain, which only the API knows.
    `img-src 'self' blob: data: https:${local ? ` ${local}` : ''}`,
    "font-src 'self'",
    `connect-src ${connect.join(' ')}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join('; ')
}
