export type Json = null | boolean | number | string | Json[] | { [key: string]: Json }

/** One entry of an auction's public log. `hash` covers the other four fields. */
export type LogEntry = {
  seq: number
  kind: 'opened' | 'bid' | 'extended' | 'revealed' | 'closed' | 'cancelled'
  data: { [key: string]: Json }
  previous: string
  hash: string
}

/** A whole log as **Save log** downloads it, oldest entry first, with the result it records. */
export type SavedLog = {
  lot: number
  title: string
  status: string
  saved_at: string
  /** The recorded winner's bidder number and the price in cents. Null for a lot with no bids. */
  winner: number | null
  price: number | null
  public_copy_url: string | null
  entries: LogEntry[]
}
