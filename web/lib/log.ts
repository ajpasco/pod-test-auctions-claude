import { inspect, stripVTControlCharacters } from 'node:util'

type Level = 'debug' | 'info' | 'warn' | 'error'

// The query of an address, which can hold a link's token. A question mark in a sentence is kept.
const query = /(\/[^\s?"'`]*)\?[^\s"'`]+/g
// Text shaped like an email address, which a line holds as "[email]" (REQ-16 AC9). It starts only
// where a run of address characters starts, so a long run is tried once (BUG-406).
const email = /(?<![\w.%+-])[\w.%+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}/g
const mask = (value: unknown) =>
  typeof value === 'string' ? value.replace(email, '[email]') : value

// Who is signed in for each recent request, by the request ID proxy.ts gives it, or the session
// call that will say. Next.js loads this file once for instrumentation.ts and again for pages, so
// both share one map on globalThis.
type UserId = number | undefined
const shared = globalThis as { lotlineLogUsers?: Map<string, UserId | Promise<UserId>> }
const users = (shared.lotlineLogUsers ??= new Map())
const remembered = 1000

/** Notes the signed-in user of a request, so its lines carry their ID as the API's do. */
export function rememberUser(requestId: string, userId: UserId | Promise<UserId>) {
  users.set(requestId, userId)
  if (users.size > remembered) users.delete(users.keys().next().value!)
  // Once answered, the ID itself, so lines written without waiting can carry it too.
  if (userId instanceof Promise)
    void userId.then((found) => {
      if (users.get(requestId) === userId) users.set(requestId, found)
    })
}

/** The user of a request, once its session call has answered. */
export async function userOf(requestId: unknown): Promise<UserId> {
  return typeof requestId === 'string' ? users.get(requestId) : undefined
}

/**
 * One JSON object on one line, with the query removed from every address, email-shaped text
 * replaced and, for a request whose user is known, that user's ID.
 */
export function logLine(level: Level, parts: unknown[], fields: Record<string, unknown> = {}) {
  const text = parts.map((part) => (typeof part === 'string' ? part : inspect(part))).join(' ')
  const message = mask(stripVTControlCharacters(text).replace(query, '$1'))
  const known = typeof fields.request_id === 'string' ? users.get(fields.request_id) : undefined
  const userId = typeof known === 'number' ? known : undefined
  const masked = Object.fromEntries(
    Object.entries(fields).map(([key, value]) => [key, mask(value)]),
  )
  const user = userId === undefined ? {} : { user_id: userId }
  return JSON.stringify({ time: new Date().toISOString(), level, message, ...masked, ...user })
}

// Kept from before logConsoleAsJson replaces it.
const print = console.log

export function log(level: Level, parts: unknown[], fields?: Record<string, unknown>) {
  print(logLine(level, parts, fields))
}

/** Sends what Next.js and libraries print through `log`, so every line is JSON. */
export function logConsoleAsJson() {
  console.debug = (...parts) => log('debug', parts)
  console.log = (...parts) => log('info', parts)
  console.info = (...parts) => log('info', parts)
  console.warn = (...parts) => log('warn', parts)
  console.error = (...parts) => log('error', parts)
}
