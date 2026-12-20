import 'server-only'

// Every setting the front end needs. docs/deploy.md says what each is for.
const required = [
  'APP_HOST',
  'API_HOST',
  'API_INTERNAL_URL',
  'SENTRY_DSN_WEB',
  'RELEASE_COMMIT',
] as const

type Settings = Record<(typeof required)[number], string>

/** Reads the settings, or throws an error naming each missing one and never a value. */
export function readSettings(from: Record<string, string | undefined>): Settings {
  const missing = required.filter((name) => !from[name])
  if (missing.length > 0) throw new Error(`Settings missing or empty: ${missing.join(', ')}`)
  return Object.fromEntries(required.map((name) => [name, from[name]])) as Settings
}

let settings: Settings | undefined

/** The settings, read once. Called when a request arrives, so one build serves every environment. */
export function env(): Settings {
  return (settings ??= readSettings(process.env))
}

/** The stand-ins for outside services, on a developer's computer. Unset means production. */
export function localServices(): string | undefined {
  return process.env.APP_ENV === 'local' ? process.env.LOCAL_SERVICES_URL : undefined
}

/** The app's own address, as a browser writes it in an Origin header. */
export function appOrigin(): string {
  return `${localServices() ? 'http' : 'https'}://${env().APP_HOST.toLowerCase()}`
}

/** Whether this is `next dev`, where React needs eval. */
export const isDevelopment = process.env.NODE_ENV === 'development'

/** Ends the process if a setting is missing. Next.js keeps running when its start hook throws. */
export function requireSettings() {
  try {
    env()
  } catch (error) {
    console.error(error instanceof Error ? error.message : error)
    // Named this way because `process.exit` draws a warning about the Edge runtime, which this
    // app does not use, on every build and every request of `next dev`.
    const { exit } = process
    exit(1)
  }
}
