import { admin } from './admin.ts'
import { browse } from './browse.ts'
import { myBids } from './my-bids.ts'
import { myListings } from './my-listings.ts'
import { profile } from './profile.ts'
import { sell } from './sell.ts'
import { settings } from './settings.ts'
import { verify } from './verify.ts'
import { watchlist } from './watchlist.ts'
import type { Feature } from './feature.ts'

/** Every feature with a menu entry, in the order the menus show them. */
export const features: readonly Feature[] = [
  ...admin,
  browse,
  watchlist,
  myBids,
  verify,
  sell,
  myListings,
  profile,
  settings,
]
