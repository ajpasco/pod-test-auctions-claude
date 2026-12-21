'use client'

import {
  createContext,
  type ReactNode,
  useContext,
  useEffect,
  useState,
  useSyncExternalStore,
} from 'react'
import { Live, liveAddress, type LotState, withLive } from '@/lib/live'
import { publicEnv } from '@/lib/public-env'

/** The lots the page shows, and the latest state of each. One connection serves them all. */
class LiveLots {
  private shown = new Map<number, number>()
  private states = new Map<number, LotState>()
  private listeners = new Set<() => void>()
  private live: Live | null = null
  private asking = false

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

  close() {
    this.live?.close()
    this.live = null
  }

  /** Every lot that mounts in one render is asked for in one message. */
  private askSoon() {
    if (this.asking) return
    this.asking = true
    queueMicrotask(() => {
      this.asking = false
      this.live ??= new Live(liveAddress(publicEnv().apiHost, window.location.protocol), (state) =>
        this.receive(state),
      )
      this.live.follow(this.shown.keys())
    })
  }

  private receive(state: LotState) {
    if (!this.shown.has(state.lot_number)) return
    this.states.set(state.lot_number, state)
    for (const listener of this.listeners) listener()
  }
}

const LiveContext = createContext<LiveLots | null>(null)

/** Holds the page's live connection. The root layout puts it around every page. */
export function LiveProvider({ children }: { children: ReactNode }) {
  const [lots] = useState(() => new LiveLots())
  useEffect(() => () => lots.close(), [lots])
  return <LiveContext value={lots}>{children}</LiveContext>
}

const never = () => () => {}

/** The lot with its latest price, bid count, status and end, which change without a reload. */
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
