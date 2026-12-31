'use client'

import {
  createContext,
  type ReactNode,
  useContext,
  useEffect,
  useState,
  useSyncExternalStore,
} from 'react'
import { liveTicket } from '@/lib/api/live-tickets'
import { Live, liveAddress, type LotState, type Standing, withLive } from '@/lib/live'
import { publicEnv } from '@/lib/public-env'

/** A lot the person has just been outbid on. */
export interface OutbidNotice {
  lotNumber: number
  title: string
}

/**
 * The lots the page shows, and the latest state of each. One connection serves them all. For a
 * signed-in person it also holds where they stand on the lots they bid on, and the notices for
 * the lots they have been outbid on (REQ-5 AC1, AC5).
 */
class LiveLots {
  private shown = new Map<number, number>()
  private states = new Map<number, LotState>()
  private standings = new Map<number, Standing>()
  private outbid: OutbidNotice[] = []
  private listeners = new Set<() => void>()
  private live: Live | null = null
  private asking = false
  private down = false
  // Told when the page should load the bell's list again (REQ-23 AC9).
  private noticeListeners = new Set<() => void>()
  readonly csrfToken: string | null

  /** `csrfToken` is the session's, or null for a visitor. */
  constructor(csrfToken: string | null) {
    this.csrfToken = csrfToken
  }

  /** A signed-in person's connection opens on every page, for the lots they bid on. */
  start() {
    if (this.csrfToken) this.askSoon()
    window.addEventListener('online', this.wake)
    document.addEventListener('visibilitychange', this.wake)
  }

  /** Back online, or a woken device showing the page again, tries at once. */
  private wake = () => {
    if (document.visibilityState === 'visible') this.live?.wake()
  }

  /** Whether the connection dropped and the page waits for the current state (REQ-5 AC2). */
  reconnecting() {
    return this.down
  }

  /** Shows a lot until the returned function is called. */
  show(lotNumber: number) {
    this.shown.set(lotNumber, (this.shown.get(lotNumber) ?? 0) + 1)
    this.askSoon()
    return () => {
      const left = (this.shown.get(lotNumber) ?? 1) - 1
      if (left > 0) {
        this.shown.set(lotNumber, left)
      } else {
        this.shown.delete(lotNumber)
        this.states.delete(lotNumber)
      }
      this.askSoon()
    }
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }

  state(lotNumber: number) {
    return this.states.get(lotNumber)
  }

  standing(lotNumber: number) {
    return this.standings.get(lotNumber)
  }

  notices() {
    return this.outbid
  }

  /** Calls `listener` each time the notices should be loaded again, until the returned function. */
  listenNotices(listener: () => void) {
    this.noticeListeners.add(listener)
    return () => {
      this.noticeListeners.delete(listener)
    }
  }

  /** Whether the person stands anywhere, which an outbid notice needs first. */
  bidding() {
    return this.standings.size > 0
  }

  dismiss(lotNumber: number) {
    this.outbid = this.outbid.filter((notice) => notice.lotNumber !== lotNumber)
    this.tell()
  }

  close() {
    window.removeEventListener('online', this.wake)
    document.removeEventListener('visibilitychange', this.wake)
    this.live?.close()
    this.live = null
  }

  /** Every lot that mounts in one render is asked for in one message. */
  private askSoon() {
    if (this.asking) return
    this.asking = true
    queueMicrotask(() => {
      this.asking = false
      const csrfToken = this.csrfToken
      this.live ??= new Live(
        liveAddress(publicEnv().apiHost, window.location.protocol),
        (state) => this.receive(state),
        undefined,
        csrfToken ? () => liveTicket(csrfToken) : undefined,
        { onDown: (down) => this.setDown(down), onNotices: () => this.heard() },
      )
      this.live.follow(this.shown.keys())
    })
  }

  private receive(state: LotState) {
    const changed = this.own(state)
    if (this.shown.has(state.lot_number)) {
      this.states.set(state.lot_number, state)
    } else if (!changed) {
      return
    }
    this.tell()
  }

  /** Keeps where the person stands. Passed while leading, they get a notice. Says if it changed. */
  private own({ lot_number: lotNumber, standing, title }: LotState) {
    const before = this.standings.get(lotNumber)
    if (standing) this.standings.set(lotNumber, standing)
    else this.standings.delete(lotNumber)
    if (standing === before) return false
    // Their own raise, or leading again, leaves nothing to raise.
    this.outbid = this.outbid.filter((notice) => notice.lotNumber !== lotNumber)
    if (before === 'leading' && standing === 'outbid' && title) {
      this.outbid = [...this.outbid, { lotNumber, title }]
    }
    return true
  }

  private heard() {
    for (const listener of this.noticeListeners) listener()
  }

  private setDown(down: boolean) {
    this.down = down
    this.tell()
  }

  private tell() {
    for (const listener of this.listeners) listener()
  }
}

const LiveContext = createContext<LiveLots | null>(null)

/**
 * Holds the page's live connection. The root layout puts it around every page, with the session's
 * CSRF token when someone is signed in. The root layout stays mounted when signing in, joining or
 * resetting a password refreshes it, so a new token starts a new connection, with a ticket or not.
 */
export function LiveProvider({
  csrfToken,
  children,
}: {
  csrfToken: string | null
  children: ReactNode
}) {
  const [lots, setLots] = useState(() => new LiveLots(csrfToken))
  if (lots.csrfToken !== csrfToken) setLots(new LiveLots(csrfToken))
  useEffect(() => {
    lots.start()
    return () => lots.close()
  }, [lots])
  return <LiveContext value={lots}>{children}</LiveContext>
}

const never = () => () => {}
const noNotices: OutbidNotice[] = []

/** Where the signed-in person stands on a live lot, as the live connection last said. */
export function useOwnStanding(lotNumber: number): Standing | undefined {
  const lots = useContext(LiveContext)
  return useSyncExternalStore(
    lots?.subscribe ?? never,
    () => lots?.standing(lotNumber),
    () => undefined,
  )
}

/**
 * The lots the person has just been outbid on, and a way to put each notice away. `bidding` says
 * whether they lead or trail anywhere, so that a notice can come.
 */
export function useOutbidNotices() {
  const lots = useContext(LiveContext)
  const subscribe = lots?.subscribe ?? never
  const notices = useSyncExternalStore(subscribe, () => lots?.notices() ?? noNotices, () => noNotices)
  const bidding = useSyncExternalStore(subscribe, () => lots?.bidding() ?? false, () => false)
  return { notices, bidding, dismiss: (lotNumber: number) => lots?.dismiss(lotNumber) }
}

/**
 * Calls `load` each time the signed-in person's notices should be loaded again: a notice of theirs
 * was written, or the connection is back after a drop (REQ-23 AC9).
 */
export function useNoticesHeard(load: () => void) {
  const lots = useContext(LiveContext)
  useEffect(() => lots?.listenNotices(load), [lots, load])
}

/**
 * Whether the live connection has dropped and not yet caught up. Until then prices and ends are
 * the last known ones, and bidding waits (REQ-5 AC2).
 */
export function useReconnecting(): boolean {
  const lots = useContext(LiveContext)
  return useSyncExternalStore(
    lots?.subscribe ?? never,
    () => lots?.reconnecting() ?? false,
    () => false,
  )
}

/**
 * The lot with its latest price, bid count, status, end, increment and start, which change
 * without a reload.
 */
export function useLive<Lot extends Parameters<typeof withLive>[0]>(lot: Lot): Lot {
  const lots = useContext(LiveContext)
  const { lot_number: lotNumber } = lot
  useEffect(() => lots?.show(lotNumber), [lots, lotNumber])
  const state = useSyncExternalStore(
    lots?.subscribe ?? never,
    () => lots?.state(lotNumber),
    () => undefined,
  )
  // The same lot loaded again, as after a refresh, is newer than the state that came before it.
  // Another lot, as when the banner moves on, takes whatever state has come for it.
  const [loaded, setLoaded] = useState<{ lot: Lot; before?: LotState }>({ lot })
  let before = loaded.before
  if (loaded.lot !== lot) {
    before = loaded.lot.lot_number === lot.lot_number ? state : undefined
    setLoaded({ lot, before })
  }
  if (!state || state === before || state.bid_count < lot.bid_count) return lot
  return withLive(lot, state)
}
