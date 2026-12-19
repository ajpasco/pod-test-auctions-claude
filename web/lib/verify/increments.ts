// The same table as api/app/auctions/increments.py. The cases in tests/vectors/ keep the two equal.

// The lowest amount each increment applies to, highest first. All in cents.
const STEPS = [
  [100_000_00, 500_00],
  [10_000_00, 100_00],
  [1_000_00, 25_00],
  [500_00, 10_00],
  [100_00, 5_00],
  [10_00, 1_00],
] as const
const BELOW_EVERY_STEP = 50

export function increment(amountCents: number): number {
  for (const [lowest, step] of STEPS) {
    if (amountCents >= lowest) return step
  }
  return BELOW_EVERY_STEP
}
