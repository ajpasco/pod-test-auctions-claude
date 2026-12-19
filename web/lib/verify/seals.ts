// The same values as api/app/log/seals.py. The cases in tests/vectors/ keep the two equal.

import { sha256 } from './fingerprints.ts'

/** What a bid's seal should be, from its maximum and its salt in hex. */
export async function seal(maximumCents: number, salt: string) {
  return sha256(`${maximumCents}:${salt}`)
}
