/**
 * The live connection (REQ-5). The page asks the API for the lots it shows, at most 100, and gets
 * each one's whole current state when it changes. Nothing else in the app opens a WebSocket.
 */

/** The most lots one page may ask for. The API refuses more. */
export const MOST_LOTS = 100

const STATUSES = ['scheduled', 'live', 'sold', 'unsold', 'cancelled'] as const

/** A lot as everyone sees it at one moment. */
export interface LotState {
  lot_number: number
  status: (typeof STATUSES)[number]
  price_cents: number
  bid_count: number
  ends_at: string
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

/** The request for these lots: each once, and the first 100. */
export function followMessage(lots: Iterable<number>) {
  return JSON.stringify({ lots: [...new Set(lots)].slice(0, MOST_LOTS) })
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
  const { lot_number, status, price_cents, bid_count, ends_at } = parsed as Record<string, unknown>
  if (
    typeof lot_number !== 'number' ||
    !STATUSES.includes(status as LotState['status']) ||
    typeof price_cents !== 'number' ||
    typeof bid_count !== 'number' ||
    typeof ends_at !== 'string'
  ) {
    return null
  }
  return { lot_number, status: status as LotState['status'], price_cents, bid_count, ends_at }
}

/** The lot with its live state in place of what the page first had, when one has come. */
export function withLive<Lot extends Omit<LotState, 'status'> & { status: string }>(
  lot: Lot,
  state: LotState | undefined,
): Lot {
  if (!state || state.lot_number !== lot.lot_number) return lot
  const { price_cents, bid_count, status, ends_at } = state
  return { ...lot, price_cents, bid_count, status, ends_at }
}

/** One connection for the page, open while it shows any lot. */
export class Live {
  private readonly address: string
  private readonly onState: (state: LotState) => void
  private readonly open: (address: string) => LiveSocket
  private socket: LiveSocket | null = null
  private asked = ''
  private wanted = ''

  constructor(
    address: string,
    onState: (state: LotState) => void,
    open: (address: string) => LiveSocket = (at) => new WebSocket(at),
  ) {
    this.address = address
    this.onState = onState
    this.open = open
  }

  /** Asks for these lots in place of the last ones. None closes the connection. */
  follow(lots: Iterable<number>) {
    this.wanted = followMessage(lots)
    if (this.wanted === followMessage([])) {
      this.close()
      return
    }
    if (!this.socket) this.connect()
    else this.ask()
  }

  close() {
    const socket = this.socket
    this.socket = null
    this.asked = ''
    if (!socket) return
    socket.onopen = socket.onmessage = socket.onclose = null
    socket.close()
  }

  private connect() {
    const socket = this.open(this.address)
    this.socket = socket
    socket.onopen = () => this.ask()
    socket.onmessage = ({ data }) => {
      const state = readMessage(data)
      if (state) this.onState(state)
    }
    // Reconnecting comes with STR-31. Until then a lost connection opens again only when the
    // page's lots change.
    socket.onclose = () => {
      if (this.socket === socket) this.socket = null
      this.asked = ''
    }
  }

  private ask() {
    if (this.socket?.readyState !== OPEN || this.asked === this.wanted) return
    this.socket.send(this.wanted)
    this.asked = this.wanted
  }
}
