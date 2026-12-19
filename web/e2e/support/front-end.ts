import { spawn, type ChildProcess } from 'node:child_process'
import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { gunzipSync } from 'node:zlib'

const web = new URL('../../', import.meta.url).pathname

/** A port of this worktree's own. 0 to 2 are the app's; tests use 3 to 9. */
export const port = (offset: number) => Number(process.env.WEB_PORT) + offset

/** A second copy of the built front end, with some settings changed. `undefined` unsets one. */
export class FrontEnd {
  output = ''
  readonly url: string
  private process: ChildProcess

  constructor(at: number, changes: Record<string, string | undefined>) {
    this.url = `http://localhost:${at}`
    const env = { ...process.env, ...changes }
    for (const [name, value] of Object.entries(changes)) if (value === undefined) delete env[name]
    this.process = spawn('node_modules/.bin/next', ['start', '-p', String(at)], { cwd: web, env })
    this.process.stdout?.on('data', (data) => (this.output += data))
    this.process.stderr?.on('data', (data) => (this.output += data))
  }

  /** The code it exits with by itself, or null if it is still running after 15 seconds. */
  exitCode(): Promise<number | null> {
    return new Promise((resolve) => {
      const timer = setTimeout(() => resolve(null), 15_000)
      this.process.once('exit', (code) => {
        clearTimeout(timer)
        resolve(code)
      })
    })
  }

  async ready() {
    for (let tries = 0; tries < 100; tries++) {
      const answer = await fetch(`${this.url}/healthz`).catch(() => null)
      if (answer?.ok) return
      await new Promise((resolve) => setTimeout(resolve, 100))
    }
    throw new Error(`The front end did not start: ${this.output}`)
  }

  async stop() {
    if (this.process.exitCode !== null) return
    const ended = new Promise((resolve) => this.process.once('exit', resolve))
    this.process.kill()
    await ended
  }
}

/** Stands in for Sentry and keeps everything it is sent. */
export class FakeSentry {
  received = ''
  private server: Server

  constructor() {
    this.server = createServer((request, response) => {
      const parts: Buffer[] = []
      request.on('data', (part) => parts.push(part))
      request.on('end', () => {
        const body = Buffer.concat(parts)
        this.received += request.headers['content-encoding'] === 'gzip' ? gunzipSync(body) : body
        this.received += '\n'
        response.writeHead(200, {
          'access-control-allow-origin': '*',
          'access-control-allow-headers': '*',
        })
        response.end('{}')
      })
    })
  }

  async start() {
    await new Promise<void>((resolve) => this.server.listen(0, '127.0.0.1', resolve))
    return `http://public@127.0.0.1:${(this.server.address() as AddressInfo).port}/1`
  }

  /** The error events received, each as the text that was sent. */
  events() {
    return this.received.split('\n').filter((line) => line.includes('"exception"'))
  }

  stop() {
    this.server.closeAllConnections()
    this.server.close()
  }
}
