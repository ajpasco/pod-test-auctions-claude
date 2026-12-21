import type { View } from '@/components/catalog-controls/view'
import { isFiltered } from '@/components/catalog-controls/view'
import type { FeaturedOut } from '@/lib/api/generated/types.gen'
import { FeaturedBanner } from './featured-banner'

/** The banner is for live auctions as they first open: not while searching, filtering or looking
 * at another view. */
export function showsFeatured(view: View) {
  return view.show === 'live' && !isFiltered(view)
}

/** The banner, once its lots come. Nothing when there are none, or when they could not be had. */
export async function Featured({ found }: { found: Promise<FeaturedOut | null> }) {
  const featured = await found
  if (!featured || featured.lots.length === 0) return null
  return <FeaturedBanner featured={featured} />
}
