#!/usr/bin/env node
// Lotline's separate verifier: checks a saved bid log on this computer, with no account, network or
// install (REQ-10 AC5). It runs the same checks as the verify page, from web/lib/verify/.
//
//   node verify.mjs auction-log.json
//
// Exits 0 when every check passes, 1 when any fails, and 2 when the file cannot be read as a log.

import { readFile } from 'node:fs/promises'
import { basename } from 'node:path'

const USAGE = 'Usage: node verify.mjs auction-log.json'

/** A plain sentence for a file that is not a log to check, and exit code 2. */
class Unreadable extends Error {}

async function read(path) {
  let text
  try {
    text = await readFile(path, 'utf8')
  } catch {
    throw new Unreadable(`There is no file at ${path} that can be read.`)
  }
  let log
  try {
    log = JSON.parse(text)
  } catch {
    throw new Unreadable(`${basename(path)} is not JSON, so it is not a saved bid log.`)
  }
  const isLog =
    typeof log === 'object' &&
    log !== null &&
    Number.isSafeInteger(log.lot) &&
    typeof log.status === 'string' &&
    Array.isArray(log.entries)
  if (!isLog) throw new Unreadable(`${basename(path)} is not a Lotline bid log: it has no lot, status and entries.`)
  return log
}

/** What the page shows for the result, as lines. Every price is written as the page writes it
 * (rule 12), with `dollars` from web/lib/format.ts. */
function result(log, verdict, dollars) {
  if (!verdict.passed) return []
  if (verdict.sealed) {
    const why = log.status === 'cancelled' ? 'The auction was cancelled' : 'The auction has not closed'
    return [`${why}, so the maximums are still sealed and there is no result to check.`]
  }
  if (verdict.winner === null) return ['No bids, so there is no winner or price.']
  const lines = [
    `Winner: Bidder ${verdict.winner}`,
    `Final price: ${dollars(verdict.price)}`,
    `Winning maximum: ${verdict.winningMaximum === null ? '–' : dollars(verdict.winningMaximum)}`,
  ]
  if (verdict.runnerUpMaximum !== null) {
    lines.push(`Runner-up’s maximum: ${dollars(verdict.runnerUpMaximum)}`, `Increment: ${dollars(verdict.increment)}`)
  }
  return lines
}

async function main(args) {
  if (args.length !== 1 || args[0].startsWith('-')) throw new Unreadable(USAGE)
  const log = await read(args[0])
  // Loaded only now, so a wrong argument or file is answered before anything else is read, and a
  // copy without these files still answers in one sentence (BUG-225).
  const { formatPrice } = await import('../../web/lib/format.ts')
  const { verify } = await import('../../web/lib/verify/checks.ts')
  const { explain, failedAt, listed, listedLabel } = await import('../../web/lib/verify/explain.ts')
  const verdict = await verify(log)
  const lines = [`Lot ${log.lot}${log.title ? ` · ${log.title}` : ''} · ${log.status}`, '']
  // The checks the page lists: for an Unsold log, the two a log with no bids can fail (BUG-252).
  const unsold = log.status === 'unsold'
  for (const check of listed(verdict, unsold)) {
    if (!verdict.ran.includes(check)) continue
    lines.push(`${verdict.failed.includes(check) ? 'Fail' : 'Pass'}  ${listedLabel(check, verdict, unsold)}`)
  }
  lines.push('')
  if (verdict.passed) {
    lines.push(verdict.sealed ? 'Entries verified.' : 'Result verified.', ...result(log, verdict, formatPrice))
  } else {
    lines.push(
      'Check failed.',
      `The log and the recorded result disagree. ${explain(verdict.faults, log)}`.trim(),
      failedAt(verdict.faults),
    )
  }
  const which = verdict.sealed ? 'Latest' : 'Final'
  if (verdict.finalFingerprint) lines.push(`${which} fingerprint: ${verdict.finalFingerprint}`)
  process.stdout.write(`${lines.join('\n')}\n`)
  return verdict.passed ? 0 : 1
}

try {
  process.exitCode = await main(process.argv.slice(2))
} catch (error) {
  // One plain sentence, never a stack trace.
  const sentence = error instanceof Unreadable ? error.message : 'The log could not be checked.'
  process.stderr.write(`${sentence}\n`)
  process.exitCode = 2
}
