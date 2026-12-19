export type Json = null | boolean | number | string | Json[] | { [key: string]: Json }

/** One entry of an auction's public log. `hash` covers the other four fields. */
export type LogEntry = {
  seq: number
  kind: 'opened' | 'bid' | 'extended' | 'revealed' | 'closed' | 'cancelled'
  data: { [key: string]: Json }
  previous: string
  hash: string
}
