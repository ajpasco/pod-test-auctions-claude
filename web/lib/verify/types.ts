export type Json = null | boolean | number | string | Json[] | { [key: string]: Json }

/** One entry of a saved log. `hash` covers the one before it and `{lot, seq, kind, data}`. */
export type LogEntry = {
  lot: number
  seq: number
  kind: 'opened' | 'bid' | 'extended' | 'revealed' | 'closed' | 'cancelled'
  data: { [key: string]: Json }
  previous: string
  hash: string
  /** A bid's receipt code. Neither stored nor hashed. */
  code?: string | null
}

/** A whole log as **Save log** downloads it, oldest entry first, with the result it records. */
export type SavedLog = {
  lot: number
  title: string
  status: string
  saved_at: string
  /** The lot's starting price in cents, in every status. */
  start: number
  /** The recorded winner's bidder number. Null unless sold. */
  winner: number | null
  /** The price the lot shows, in cents: current while live, final once sold, else null. */
  price: number | null
  public_copy_url: string | null
  entries: LogEntry[]
}
