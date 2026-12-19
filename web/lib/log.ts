import { inspect, stripVTControlCharacters } from 'node:util'

type Level = 'debug' | 'info' | 'warn' | 'error'

// The query of an address, which can hold a link's token. A question mark in a sentence is kept.
const query = /(\/[^\s?"'`]*)\?[^\s"'`]+/g

/** One JSON object on one line, with the query removed from every address. */
export function logLine(level: Level, parts: unknown[], fields: Record<string, unknown> = {}) {
  const text = parts.map((part) => (typeof part === 'string' ? part : inspect(part))).join(' ')
  const message = stripVTControlCharacters(text).replace(query, '$1')
  return JSON.stringify({ time: new Date().toISOString(), level, message, ...fields })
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
