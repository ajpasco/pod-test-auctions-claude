import { createServer, request as send, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { expect, type Page, test } from '@playwright/test'
import { truncate } from './support/database.ts'
import { FrontEnd, port } from './support/front-end.ts'
import { loadSampleData } from './support/session.ts'

const banner = (page: Page) => page.getByRole('region', { name: 'Featured auctions' })
const heading = (page: Page) => page.getByRole('heading', { level: 1 })
const sortBy = (page: Page) => page.getByRole('main').getByLabel('Sort by')
const chips = (page: Page) => page.getByRole('group', { name: 'Category' })
const cards = (page: Page) => page.getByRole('main').getByRole('article')
const placeholder = (page: Page) => page.getByRole('group', { name: 'Loading auctions' })
/** What holds the banner's place while it loads. */
const space = (page: Page) => page.locator('main > [aria-hidden="true"]')

/** A latch a test opens when it wants the held answers to go on. */
function latch() {
  let open = () => {}
  const opened = new Promise<void>((resolve) => (open = resolve))
  return { opened, open }
}

/** Stands between a front end and the API. A test can hold the banner's or the catalog's answers. */
class Gate {
  /** What the banner's answer waits for. */
  featured: Promise<void> = Promise.resolve()
  /** What the catalog's answer waits for. */
  lots: Promise<void> = Promise.resolve()
  /** How the banner's call is answered: passed on, refused, or with no lots. */
  featuredAnswer: 'onward' | 'fail' | 'empty' = 'onward'
  private server: Server

  constructor() {
    this.server = createServer(async (request, response) => {
      const path = request.url ?? ''
      if (path.startsWith('/api/featured')) {
        await this.featured
        if (this.featuredAnswer === 'fail') return void request.socket.destroy()
        if (this.featuredAnswer === 'empty') {
          response.writeHead(200, { 'content-type': 'application/json' })
          return void response.end(JSON.stringify({ lots: [], now: new Date().toISOString() }))
        }
      }
      if (path.startsWith('/api/lots')) await this.lots
      const { method, headers } = request
      const onward = send({ port: process.env.API_PORT, path, method, headers }, (answer) => {
        response.writeHead(answer.statusCode!, answer.headers)
        answer.pipe(response)
      })
      onward.on('error', () => response.destroy())
      request.pipe(onward)
    })
  }

  async start() {
    await new Promise<void>((resolve) => this.server.listen(0, '127.0.0.1', resolve))
    return `http://127.0.0.1:${(this.server.address() as AddressInfo).port}`
  }

  stop() {
    this.server.closeAllConnections()
    this.server.close()
  }
}

let gate: Gate
let frontEnd: FrontEnd

test.beforeAll(async () => {
  gate = new Gate()
  frontEnd = new FrontEnd(port(7), { API_INTERNAL_URL: await gate.start() })
  await frontEnd.ready()
})

test.afterAll(async () => {
  await frontEnd?.stop()
  gate?.stop()
})

test.beforeEach(() => {
  truncate('users, rate_limits CASCADE')
  loadSampleData()
  gate.featured = Promise.resolve()
  gate.lots = Promise.resolve()
  gate.featuredAnswer = 'onward'
})

/** Where the heading and the controls sit. */
async function places(page: Page) {
  return Promise.all([heading(page), sortBy(page), chips(page)].map(async (part) => (await part.boundingBox())!.y))
}

/** Nothing sits above the controls: the heading's block is the first thing in the page's main part. */
async function noGap(page: Page) {
  await expect(space(page)).toHaveCount(0)
  const first = await page
    .getByRole('main')
    .evaluate((main) => main.firstElementChild?.contains(main.querySelector('h1')) ?? false)
  expect(first).toBe(true)
}

test('with both calls held, the heading, the controls and the placeholder cards show at once', async ({
  page,
}) => {
  const featured = latch()
  const lots = latch()
  gate.featured = featured.opened
  gate.lots = lots.opened
  try {
    await page.goto(frontEnd.url, { waitUntil: 'commit' })
    await expect(heading(page)).toHaveText('Live auctions')
    await expect(sortBy(page)).toBeVisible()
    await expect(chips(page)).toBeVisible()
    await expect(placeholder(page)).toBeVisible()
    await expect(banner(page)).toHaveCount(0)
  } finally {
    featured.open()
    lots.open()
  }
  await expect(cards(page).first()).toBeVisible()
  await expect(banner(page)).toBeVisible()
})

for (const width of [1280, 390]) {
  test(`at ${width}, the heading and the controls keep their place when a late banner arrives`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 800 })
    const featured = latch()
    gate.featured = featured.opened
    let before: number[]
    try {
      await page.goto(frontEnd.url, { waitUntil: 'commit' })
      await expect(cards(page).first()).toBeVisible()
      await expect(banner(page)).toHaveCount(0)
      // The space is empty: nothing drawn, no words, nothing for a screen reader.
      await expect(space(page)).toHaveCount(1)
      await expect(space(page)).toHaveText('')
      await expect(space(page)).toHaveCSS('visibility', 'hidden')
      expect((await space(page).boundingBox())!.height).toBeGreaterThan(0)
      before = await places(page)
      await page.waitForTimeout(3_000)
    } finally {
      featured.open()
    }
    await expect(banner(page)).toBeVisible()
    await expect(space(page)).toHaveCount(0)
    expect(await places(page)).toEqual(before)
  })
}

for (const answer of ['fail', 'empty'] as const) {
  test(`when the banner's call ${answer === 'fail' ? 'fails' : 'has no lots'}, no gap stays`, async ({
    page,
  }) => {
    gate.featuredAnswer = answer
    await page.goto(frontEnd.url)
    await expect(cards(page).first()).toBeVisible()
    await expect(banner(page)).toHaveCount(0)
    await noGap(page)
  })
}
