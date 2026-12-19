import { spawn, spawnSync } from 'node:child_process'
import { port } from './front-end.ts'

const cwd = new URL('../../', import.meta.url).pathname
const next = 'node_modules/.bin/next'
const folder = 'e2e/support/parts'

/** Builds and starts the page in `parts/`, which shows every shared part. */
export async function startParts() {
  const build = spawnSync(next, ['build', folder], { cwd, encoding: 'utf8' })
  if (build.status !== 0) throw new Error(`The parts page did not build: ${build.stdout}${build.stderr}`)

  const url = `http://localhost:${port(4)}`
  const server = spawn(next, ['start', folder, '-p', String(port(4))], { cwd, stdio: 'ignore' })
  const ended = new Promise((resolve) => server.once('exit', resolve))
  const stop = async () => {
    server.kill()
    await ended
  }
  for (let tries = 0; tries < 100; tries++) {
    if ((await fetch(url).catch(() => null))?.ok) return { url, stop }
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  await stop()
  throw new Error('The parts page did not start.')
}
