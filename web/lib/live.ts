/**
 * The live connection (REQ-5). The page asks the API for the lots it shows, at most 100, and gets
 * each one's whole current state when it changes. Nothing else in the app opens a WebSocket.
 *
 * A signed-in page first gets a one-minute ticket and sends it in its first message, never in the
 * address. The API then also sends the lots the person has bid on, wherever they are, each with
 * where they stand and the lot's title, and `{"notices": true}` whenever a notice of theirs is
 * written, so the bell loads its list again.
 */

/** The most lots one page may ask for. The API refuses more. */
export const MOST_LOTS = 100

const STATUSES = ['scheduled', 'live', 'sold', 'unsold', 'cancelled'] as const
const STANDINGS = ['leading', 'outbid'] as const

/** Where a signed-in bidder stands on a live lot they bid on. */
export type Standing = (typeof STANDINGS)[number]

/** A lot as everyone sees it at one moment. */
export interface LotState {
  lot_number: number
  status: (typeof STATUSES)[number]
  price_cents: number
  bid_count: number
  ends_at: string
  /**
   * The step a bid rises by at this price (BUG-190), and the start, which a scheduled lot's edit
   * moves (BUG-128). An older API copy leaves them out, and the page keeps what it had.
   */
  increment_cents?: number
  starts_at?: string
  /** Only in a bidder's own messages, for a live lot they bid on. */
  standing?: Standing
  title?: string
}

/** What `Live` needs from the browser's WebSocket. */
export interface LiveSocket {
  readonly readyState: number
  onopen: ((event: Event) => void) | null
  onmessage: ((event: MessageEvent) => void) | null
  onclose: ((event: CloseEvent) => void) | null
  send(data: string): void
  close(): void
}

const OPEN = 1

/** The API's live address, secure when the page is. */
export function liveAddress(apiHost: string, pageProtocol: string) {
  return `${pageProtocol === 'https:' ? 'wss' : 'ws'}://${apiHost}/ws`
}

/** The request for these lots: each once, and the first 100. A ticket goes in the first only. */
export function followMessage(lots: Iterable<number>, ticket?: string) {
  const asked = { lots: [...new Set(lots)].slice(0, MOST_LOTS) }
  return JSON.stringify(ticket ? { ...asked, ticket } : asked)
}

/** A message's lot state, or null when it is anything else. */
export function readMessage(data: unknown): LotState | null {
  if (typeof data !== 'string') return null
  let parsed: unknown
  try {
    parsed = JSON.parse(data)
  } catch {
    return null
  }
  if (typeof parsed !== 'object' || parsed === null) return null
  const { lot_number, status, price_cents, bid_count, ends_at, increment_cents, starts_at, standing, title } =
    parsed as Record<string, unknown>
  if (
    typeof lot_number !== 'number' ||
    !STATUSES.includes(status as LotState['status']) ||
    typeof price_cents !== 'number' ||
    typeof bid_count !== 'number' ||
    typeof ends_at !== 'string'
  ) {
    return null
  }
  const state: LotState = {
    lot_number,
    status: status as LotState['status'],
    price_cents,
    bid_count,
    ends_at,
  }
  if (typeof increment_cents === 'number') state.increment_cents = increment_cents
  if (typeof starts_at === 'string') state.starts_at = starts_at
  if (STANDINGS.includes(standing as Standing) && typeof title === 'string') {
    return { ...state, standing: standing as Standing, title }
  }
  return state
}

/**
 * Whether the message is the sign that a notice of the person's was written, `{"notices": true}`:
 * the page then loads the bell's list again (REQ-23 AC9).
 */
export function readNotices(data: unknown): boolean {
  if (typeof data !== 'string') return false
  try {
    const parsed: unknown = JSON.parse(data)
    return typeof parsed === 'object' && parsed !== null && (parsed as { notices?: unknown }).notices === true
  } catch {
    return false
  }
}

/**
 * The lot with its live state in place of what the page first had, when one has come. An
 * increment or start the state lacks stays as the lot had it.
 */
export function withLive<Lot extends Omit<LotState, 'status'> & { status: string }>(
  lot: Lot,
  state: LotState | undefined,
): Lot {
  if (!state || state.lot_number !== lot.lot_number) return lot
  const { price_cents, bid_count, status, ends_at, increment_cents, starts_at } = state
  return {
    ...lot,
    price_cents,
    bid_count,
    status,
    ends_at,
    ...(increment_cents === undefined ? {} : { increment_cents }),
    ...(starts_at === undefined ? {} : { starts_at }),
  }
}

/**
 * The lot as an accepted bid's answer left it, while that answer is newer than the lot: a lot
 * loaded before the bid has fewer bids. One loaded since then is as new, or newer.
 */
export function withBid<Lot extends Pick<LotState, 'price_cents' | 'bid_count' | 'ends_at'>>(
  lot: Lot,
  bid: Pick<LotState, 'price_cents' | 'bid_count' | 'ends_at'>,
): Lot {
  if (lot.bid_count >= bid.bid_count) return lot
  const { price_cents, bid_count, ends_at } = bid
  return { ...lot, price_cents, bid_count, ends_at }
}

/** Shown while the live connection is down (REQ-5 AC2). The front end owns these words. */
export const reconnecting = 'Reconnecting'

/** Where bidding waits while the connection is down. */
export const waitForReturn = 'You can bid again once we’re back.'

const FIRST_WAIT = 500
const LONGEST_WAIT = 30_000

/**
 * How long to wait before try number `attempt` (from 0): it doubles each time, up to half a
 * minute, and a random part of it spreads the pages an API restart dropped all at once.
 */
export function reconnectWait(attempt: number, random: () => number = Math.random) {
  const most = Math.min(LONGEST_WAIT, FIRST_WAIT * 2 ** Math.min(attempt, 16))
  return Math.round(most / 2 + (random() * most) / 2)
}

export interface LiveOptions {
  /** Told when the connection drops (true) and when it is back with the current state (false). */
  onDown?: (down: boolean) => void
  /** The wait before each try, in milliseconds. */
  wait?: (attempt: number) => number
  /**
   * Told to load the notices again: when the API says one was written, and when the connection
   * is back after a drop, as one may have come meanwhile.
   */
  onNotices?: () => void
}

/**
 * One connection for the page, open while it shows any lot. When it drops, it tries again with
 * growing waits, each time with a new ticket. The API sends each lot as it is now when asked, so
 * the first state on the new connection catches the page up (REQ-5 AC2).
 */
export class Live {
  private readonly address: string
  private readonly onState: (state: LotState) => void
  private readonly open: (address: string) => LiveSocket
  private readonly ticket: (() => Promise<string | null>) | undefined
  private readonly onDown: (down: boolean) => void
  private readonly wait: (attempt: number) => number
  private readonly onNotices: () => void
  private socket: LiveSocket | null = null
  private wanted: number[] = []
  private asked = ''
  // Until the first message has gone, with the ticket when there is one.
  private started = false
  private down = false
  // Tries since the connection was last back.
  private attempt = 0
  // Whether the connection dropped since it was opened.
  private dropped = false
  private retry: ReturnType<typeof setTimeout> | null = null

  /** `ticket`, for a signed-in person, makes the ticket the first message carries. */
  constructor(
    address: string,
    onState: (state: LotState) => void,
    open: (address: string) => LiveSocket = (at) => new WebSocket(at),
    ticket?: () => Promise<string | null>,
    { onDown = () => {}, wait = reconnectWait, onNotices = () => {} }: LiveOptions = {},
  ) {
    this.address = address
    this.onState = onState
    this.open = open
    this.ticket = ticket
    this.onDown = onDown
    this.wait = wait
    this.onNotices = onNotices
  }

  /**
   * Asks for these lots in place of the last ones. None closes a visitor's connection. A
   * signed-in person's stays open, for the lots they bid on. During a wait, they are asked for on
   * return.
   */
  follow(lots: Iterable<number>) {
    this.wanted = [...lots]
    if (this.wanted.length === 0 && !this.ticket) {
      this.close()
      return
    }
    if (!this.socket && !this.retry) this.connect()
    else if (this.started) this.ask()
  }

  /** Tries again now instead of at the end of the wait, as when the device is back online. */
  wake() {
    if (!this.retry) return
    clearTimeout(this.retry)
    this.retry = null
    this.connect()
  }

  close() {
    const socket = this.socket
    this.socket = null
    this.asked = ''
    this.started = false
    this.attempt = 0
    this.dropped = false
    if (this.retry) clearTimeout(this.retry)
    this.retry = null
    this.setDown(false)
    if (!socket) return
    socket.onopen = socket.onmessage = socket.onclose = null
    socket.close()
  }

  private connect() {
    const socket = this.open(this.address)
    this.socket = socket
    socket.onopen = async () => {
      const ticket = this.ticket ? await this.ticket() : null
      if (this.socket !== socket || socket.readyState !== OPEN) return
      socket.send(followMessage(this.wanted, ticket ?? undefined))
      this.asked = followMessage(this.wanted)
      this.started = true
      if (this.dropped) {
        this.dropped = false
        this.onNotices()
      }
    }
    socket.onmessage = ({ data }) => {
      if (this.socket !== socket) return
      if (readNotices(data)) {
        this.onNotices()
        return
      }
      const state = readMessage(data)
      if (!state) return
      // Back: the API sends the current state first.
      this.attempt = 0
      this.onState(state)
      this.setDown(false)
    }
    socket.onclose = () => {
      if (this.socket !== socket) return
      this.socket = null
      this.asked = ''
      this.started = false
      this.dropped = true
      this.setDown(true)
      const wait = this.wait(this.attempt)
      this.attempt += 1
      this.retry = setTimeout(() => {
        this.retry = null
        this.connect()
      }, wait)
    }
  }

  private setDown(down: boolean) {
    if (this.down === down) return
    this.down = down
    this.onDown(down)
  }

  private ask() {
    const message = followMessage(this.wanted)
    if (this.socket?.readyState !== OPEN || this.asked === message) return
    this.socket.send(message)
    this.asked = message
  }
}
