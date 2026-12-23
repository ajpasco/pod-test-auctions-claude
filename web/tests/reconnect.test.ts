import assert from 'node:assert/strict'
import { afterEach, beforeEach, mock, test } from 'node:test'
import {
  Live,
  type LiveSocket,
  type LotState,
  followMessage,
  reconnecting,
  reconnectWait,
} from '../lib/live.ts'

// STR-31: a dropped live connection tries again with growing waits, and catches up once back.

const state: LotState = {
  lot_number: 1308,
  status: 'live',
  price_cents: 128_500_00,
  bid_count: 47,
  ends_at: '2026-12-21T22:00:00Z',
}

/** Stands in for the browser's WebSocket, and keeps what is sent. */
class FakeSocket implements LiveSocket {
  static made: FakeSocket[] = []
  sent: string[] = []
  closed = false
  readyState = 0
  onopen: (() => void) | null = null
  onmessage: ((event: { data: unknown }) => void) | null = null
  onclose: (() => void) | null = null
  constructor() {
    FakeSocket.made.push(this)
  }
  send(data: string) {
    assert.equal(this.readyState, 1, 'sent before the connection opened')
    this.sent.push(data)
  }
  close() {
    this.closed = true
    this.readyState = 3
  }
  open() {
    this.readyState = 1
    this.onopen?.()
  }
  receive(data: unknown) {
    this.onmessage?.({ data })
  }
  /** The network or the API ends it. */
  drop() {
    this.readyState = 3
    this.onclose?.()
  }
}

/** Lets the ticket's promise settle. */
const settle = () => new Promise<void>((done) => setImmediate(done))

function live(options: { ticket?: () => Promise<string | null>; wait?: (attempt: number) => number } = {}) {
  const got: LotState[] = []
  const down: boolean[] = []
  const connection = new Live(
    'wss://api.example.com/ws',
    (each) => got.push(each),
    () => new FakeSocket(),
    options.ticket,
    { onDown: (each) => down.push(each), wait: options.wait },
  )
  const socket = () => FakeSocket.made.at(-1)!
  return { connection, got, down, socket }
}

beforeEach(() => {
  FakeSocket.made = []
  mock.timers.enable({ apis: ['setTimeout'] })
})

afterEach(() => {
  mock.timers.reset()
  mock.restoreAll()
})

test('the words are the front end’s own', () => {
  assert.equal(reconnecting, 'Reconnecting')
})

test('each wait is longer than the last, up to half a minute', () => {
  const lowest = (attempt: number) => reconnectWait(attempt, () => 0)
  const highest = (attempt: number) => reconnectWait(attempt, () => 0.999999)
  for (let attempt = 1; attempt < 12; attempt += 1) {
    assert.ok(lowest(attempt) >= lowest(attempt - 1), `attempt ${attempt}`)
    assert.ok(highest(attempt) >= highest(attempt - 1), `attempt ${attempt}`)
  }
  assert.ok(lowest(3) > highest(0), 'the waits grow')
  // Back within a second after a short cut.
  assert.ok(highest(0) <= 1000)
  // Never so long that a woken laptop waits minutes.
  assert.ok(highest(40) <= 30_000)
  assert.ok(lowest(40) >= 10_000)
})

test('cut the connection with a lot open: it is down, and the last state stays', async () => {
  const { connection, got, down, socket } = live()
  connection.follow([1308])
  socket().open()
  socket().receive(JSON.stringify(state))
  socket().drop()
  assert.deepEqual(down, [true])
  // Nothing more than what had come.
  assert.deepEqual(got, [state])
})

test('a rival bids during the cut: on return it asks again and the new price comes', async () => {
  const { connection, got, down, socket } = live({ wait: () => 2000 })
  connection.follow([1308])
  socket().open()
  socket().receive(JSON.stringify(state))
  socket().drop()
  mock.timers.tick(1999)
  assert.equal(FakeSocket.made.length, 1, 'waits before trying again')
  mock.timers.tick(1)
  assert.equal(FakeSocket.made.length, 2)
  socket().open()
  await settle()
  assert.deepEqual(socket().sent, [followMessage([1308])])
  // Still down until the current state has come.
  assert.deepEqual(down, [true])
  const raised = { ...state, price_cents: 129_500_00, bid_count: 48 }
  socket().receive(JSON.stringify(raised))
  assert.deepEqual(got, [state, raised])
  assert.deepEqual(down, [true, false])
})

test('a late bid extends the end during the cut: on return the new end comes', async () => {
  const { connection, got, socket } = live({ wait: () => 100 })
  connection.follow([1308])
  socket().open()
  socket().drop()
  mock.timers.tick(100)
  socket().open()
  await settle()
  const later = { ...state, ends_at: '2026-12-21T22:02:00Z', bid_count: 48 }
  socket().receive(JSON.stringify(later))
  assert.equal(got.at(-1)?.ends_at, '2026-12-21T22:02:00Z')
})

test('each failed try waits longer, and being back starts the waits again', async () => {
  const waits: number[] = []
  const { connection, socket } = live({
    wait: (attempt) => {
      waits.push(attempt)
      return 10
    },
  })
  connection.follow([1308])
  socket().open()
  socket().drop()
  mock.timers.tick(10)
  // Refused before it opened.
  socket().drop()
  mock.timers.tick(10)
  // Opened, but closed before anything came.
  socket().open()
  await settle()
  socket().drop()
  mock.timers.tick(10)
  socket().open()
  await settle()
  socket().receive(JSON.stringify(state))
  socket().drop()
  assert.deepEqual(waits, [0, 1, 2, 0])
})

test('a cut shorter than a second loses no update', async () => {
  const { connection, got, socket } = live()
  connection.follow([1308])
  socket().open()
  socket().receive(JSON.stringify(state))
  socket().drop()
  mock.timers.tick(1000)
  assert.equal(FakeSocket.made.length, 2, 'tried again within a second')
  socket().open()
  await settle()
  // The API sends each lot as it is now when it is asked for.
  const missed = { ...state, price_cents: 129_000_00, bid_count: 48 }
  socket().receive(JSON.stringify(missed))
  assert.deepEqual(got.at(-1), missed)
})

test('restart an API copy with 100 viewers: all return, at spread-out times', async () => {
  const viewers = Array.from({ length: 100 }, () => live())
  const sockets: FakeSocket[] = []
  for (const viewer of viewers) {
    viewer.connection.follow([1308])
    const socket = viewer.socket()
    sockets.push(socket)
    socket.open()
  }
  for (const socket of sockets) socket.drop()
  const times: number[] = []
  let made = FakeSocket.made.length
  for (let at = 0; at <= 1000 && times.length < 100; at += 1) {
    mock.timers.tick(1)
    for (; made < FakeSocket.made.length; made += 1) times.push(at)
  }
  assert.equal(times.length, 100, 'every viewer tried again')
  assert.ok(new Set(times).size >= 50, `only ${new Set(times).size} different moments`)
  assert.ok(Math.max(...times) - Math.min(...times) >= 100, 'spread over at least 100 ms')
})

test('wake a laptop after an hour: it connects with a new ticket and gets the right state', async () => {
  let made = 0
  const ticket = async () => `ticket-${++made}`
  const { connection, got, down, socket } = live({ ticket })
  connection.follow([1308])
  socket().open()
  await settle()
  assert.deepEqual(JSON.parse(socket().sent[0]!), { lots: [1308], ticket: 'ticket-1' })
  socket().drop()
  // Asleep: every try fails until the network is back.
  for (let minute = 0; minute < 60; minute += 1) {
    mock.timers.tick(60_000)
    socket().drop()
  }
  mock.timers.tick(30_000)
  socket().open()
  await settle()
  assert.deepEqual(JSON.parse(socket().sent[0]!), { lots: [1308], ticket: 'ticket-2' })
  const now = { ...state, price_cents: 140_000_00, bid_count: 60, standing: 'outbid' as const, title: '1989 Porsche 911 Turbo' }
  socket().receive(JSON.stringify(now))
  assert.deepEqual(got.at(-1), now)
  assert.equal(down.at(-1), false)
})

test('waking tries again at once instead of waiting', async () => {
  const { connection, socket } = live({ wait: () => 30_000 })
  connection.follow([1308])
  socket().open()
  socket().drop()
  connection.wake()
  assert.equal(FakeSocket.made.length, 2)
  // The wait that was set does not open a third.
  mock.timers.tick(30_000)
  assert.equal(FakeSocket.made.length, 2)
  // An open connection is left alone.
  socket().open()
  connection.wake()
  assert.equal(FakeSocket.made.length, 2)
})

test('new lots during the wait are asked for on return, not sooner', async () => {
  const { connection, socket } = live({ wait: () => 500 })
  connection.follow([1308])
  socket().open()
  socket().drop()
  connection.follow([1308, 1304])
  assert.equal(FakeSocket.made.length, 1)
  mock.timers.tick(500)
  socket().open()
  await settle()
  assert.deepEqual(socket().sent, [followMessage([1308, 1304])])
})

test('closing on purpose never tries again', async () => {
  const { connection, down, socket } = live({ wait: () => 10 })
  connection.follow([1308])
  socket().open()
  connection.close()
  mock.timers.tick(1000)
  assert.equal(FakeSocket.made.length, 1)
  assert.deepEqual(down, [])
  // Nor does a close during a wait.
  connection.follow([1308])
  socket().open()
  socket().drop()
  connection.close()
  mock.timers.tick(1000)
  assert.equal(FakeSocket.made.length, 2)
  assert.equal(down.at(-1), false, 'closed is not reconnecting')
})
