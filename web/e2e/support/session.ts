import { execFileSync } from 'node:child_process'
import type { BrowserContext } from '@playwright/test'

const root = new URL('../../../', import.meta.url).pathname

/** Loads the sample accounts. Safe to call many times. */
export function loadSampleData() {
  execFileSync('bin/sample-data', { cwd: root })
}

/** Signs the browser in as a sample account, without the sign-in page. */
export async function signIn(context: BrowserContext, baseURL: string, email: string) {
  const value = execFileSync('bin/sample-session', [email], { cwd: root, encoding: 'utf8' }).trim()
  await context.addCookies([
    { name: 'lotline_session', value, url: baseURL, httpOnly: true, secure: true, sameSite: 'Lax' },
  ])
}
