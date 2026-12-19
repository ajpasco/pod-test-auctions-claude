// The same values as api/app/log/fingerprints.py. The cases in tests/vectors/ keep the two equal.

import type { Json, LogEntry } from './types.ts'

/** The one way to write a value as JSON: sorted keys, no spaces, whole numbers only. */
export function canonical(value: Json): string {
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`
  if (typeof value === 'object' && value !== null) {
    const fields = Object.keys(value)
      .sort()
      .map((key) => {
        // Python sorts some other characters differently.
        if ([...key].some((character) => character > '\x7f')) throw new TypeError('A key is not ASCII text')
        return `${canonical(key)}:${canonical(value[key])}`
      })
    return `{${fields.join(',')}}`
  }
  if (typeof value === 'number' && !Number.isSafeInteger(value)) {
    throw new TypeError('A number is a fraction or too large')
  }
  if (typeof value === 'string' && (value.includes('\0') || !value.isWellFormed())) {
    throw new TypeError('Text has a zero character or half of a surrogate pair')
  }
  return JSON.stringify(value)
}

/** The SHA-256 of a text's UTF-8 bytes, in hex. */
export async function sha256(text: string) {
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('')
}

/** What an entry's `hash` should be. Throws a TypeError if its data could not be in a real log. */
export async function fingerprint({ seq, kind, data, previous }: Omit<LogEntry, 'hash'>) {
  return sha256(canonical({ seq, kind, data, previous }))
}

/** `bidNumber` is the bid's place among the auction's bids, not its entry's in the log. */
export function receiptCode(bidNumber: number, hash: string) {
  return `${bidNumber}-${hash.slice(0, 12)}`
}
