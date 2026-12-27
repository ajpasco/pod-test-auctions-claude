import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  Live,
  type LiveSocket,
  type LotState,
  followMessage,
  liveAddress,
  MOST_LOTS,
  readMessage,
  withBid,
  withLive,
} from '../lib/live.ts'

const state: LotState = {
  lot_number: 1308,
  status: 'live',
  price_cents: 129_500_00,
  bid_count: 48,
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
  readonly address: string
  constructor(address: string) {
    this.address = address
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
}

function live() {
  FakeSocket.made = []
  const got: LotState[] = []
  const connection = new Live(
    'wss://api.example.com/ws',
    (each) => got.push(each),
    (address) => new FakeSocket(address),
  )
  const socket = () => FakeSocket.made.at(-1)!
  return { connection, got, socket }
}

test('the address is the API host with the page’s security', () => {
  assert.equal(liveAddress('api.lotline.app', 'https:'), 'wss://api.lotline.app/ws')
  assert.equal(liveAddress('localhost:3101', 'http:'), 'ws://localhost:3101/ws')
})

test('the browser asks for each lot once, and for at most 100', () => {
  assert.equal(MOST_LOTS, 100)
  assert.deepEqual(JSON.parse(followMessage([1308, 1304, 1308])), { lots: [1308, 1304] })
  const many = Array.from({ length: 150 }, (_, at) => 2001 + at)
  const { lots } = JSON.parse(followMessage(many)) as { lots: number[] }
  assert.deepEqual(lots, many.slice(0, 100))
})

test('a message is read only when it is a lot’s whole state', () => {
  assert.deepEqual(readMessage(JSON.stringify(state)), state)
  // Anything else the API might add is left out.
  assert.deepEqual(readMessage(JSON.stringify({ ...state, extra: 1 })), state)
  for (const junk of [
    'not json',
    '[]',
    'null',
    JSON.stringify({ ...state, price_cents: '129500' }),
    JSON.stringify({ ...state, status: 'gone' }),
    JSON.stringify({ lot_number: 1308 }),
    new ArrayBuffer(2),
  ]) {
    assert.equal(readMessage(junk), null, String(junk))
  }
})

test('the live state replaces a lot’s price, count, status and end', () => {
  const card = {
    lot_number: 1308,
    title: '1989 Porsche 911 Turbo',
    status: 'live' as const,
    price_cents: 128_500_00,
    bid_count: 47,
    ends_at: '2026-12-21T21:58:00Z',
  }
  assert.deepEqual(withLive(card, state), { ...card, ...state })
  assert.equal(withLive(card, undefined), card)
  // Another lot's state changes nothing.
  assert.equal(withLive(card, { ...state, lot_number: 1304 }), card)
})

test('no lots, no connection', () => {
  const { connection } = live()
  connection.follow([])
  assert.equal(FakeSocket.made.length, 0)
})

test('it connects for the first lots and asks for them once open', () => {
  const { connection, socket } = live()
  connection.follow([1308, 1304])
  assert.equal(socket().address, 'wss://api.example.com/ws')
  assert.deepEqual(socket().sent, [])
  socket().open()
  assert.deepEqual(socket().sent, [JSON.stringify({ lots: [1308, 1304] })])
})

test('a change to the lots shown asks again on the same connection', () => {
  const { connection, socket } = live()
  connection.follow([1308])
  socket().open()
  connection.follow([1308, 1291])
  connection.follow([1308, 1291])
  assert.equal(FakeSocket.made.length, 1)
  assert.deepEqual(socket().sent, [followMessage([1308]), followMessage([1308, 1291])])
})

test('states reach the page, and junk is dropped', () => {
  const { connection, got, socket } = live()
  connection.follow([1308])
  socket().open()
  socket().receive('junk')
  socket().receive(JSON.stringify(state))
  assert.deepEqual(got, [state])
})

test('no lots left closes the connection, and closing it sends nothing more', () => {
  const { connection, got, socket } = live()
  connection.follow([1308])
  socket().open()
  connection.follow([])
  assert.equal(socket().closed, true)
  socket().receive(JSON.stringify(state))
  assert.deepEqual(got, [])
  connection.follow([1308])
  assert.equal(FakeSocket.made.length, 2)
  connection.close()
  assert.equal(socket().closed, true)
})

test('a receipt shows the lot as its bid left it, until the lot is newer (STR-61)', () => {
  const loaded = { ...state, price_cents: 128_500_00, bid_count: 47, ends_at: '2026-12-21T21:00:00Z', title: 'P' }
  const bid = { price_cents: 129_000_00, bid_count: 48, ends_at: '2026-12-21T21:02:00Z' }
  assert.deepEqual(withBid(loaded, bid), { ...loaded, ...bid })
  // Loaded again after the bid, the lot is as new as the answer, or newer.
  const again = { ...loaded, price_cents: 129_000_00, bid_count: 48, status: 'sold' as const }
  assert.equal(withBid(again, bid), again)
  const later = { ...loaded, price_cents: 130_000_00, bid_count: 49 }
  assert.equal(withBid(later, bid), later)
})

/** A signed-in page's connection that counts each time it is told to load the notices again. */
function signedIn() {
  FakeSocket.made = []
  const got: LotState[] = []
  const heard = { notices: 0 }
  const connection = new Live(
    'wss://api.example.com/ws',
    (each) => got.push(each),
    (address) => new FakeSocket(address),
    async () => 'a-ticket',
    { wait: () => 0, onNotices: () => (heard.notices += 1) },
  )
  const socket = () => FakeSocket.made.at(-1)!
  return { connection, got, heard, socket }
}

const turn = () => new Promise((done) => setTimeout(done, 5))

test('the notices sign tells the page to load the list, and is no lot’s state (STR-71)', async () => {
  const { connection, got, heard, socket } = signedIn()
  connection.follow([1308])
  socket().open()
  await turn()
  assert.equal(heard.notices, 0, 'the first connection loads nothing extra')
  socket().receive(JSON.stringify({ notices: true }))
  assert.equal(heard.notices, 1)
  assert.deepEqual(got, [])
  for (const other of [{ notices: false }, { notices: 'yes' }, { notice: true }, null]) {
    socket().receive(JSON.stringify(other))
  }
  socket().receive('junk')
  assert.equal(heard.notices, 1)
  connection.close()
})

test('when the connection drops and returns, the list is loaded again (STR-71)', async () => {
  const { connection, heard, socket } = signedIn()
  connection.follow([])
  socket().open()
  await turn()
  assert.equal(heard.notices, 0)
  socket().onclose?.()
  await turn()
  assert.equal(FakeSocket.made.length, 2)
  assert.equal(heard.notices, 0, 'nothing is loaded while it is down')
  socket().open()
  await turn()
  assert.equal(heard.notices, 1)
  connection.close()
})
