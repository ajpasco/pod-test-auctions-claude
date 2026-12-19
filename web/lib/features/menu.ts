import type { Feature, Viewer } from './feature.ts'

export interface MenuItem {
  label: string
  href: string
}

/** The entries of one menu that are ready and meant for this person, in the order given. */
export function menu(
  features: readonly Feature[],
  place: Feature['place'],
  viewer: Viewer,
): MenuItem[] {
  return features.flatMap(({ label, href, audience, ...feature }) => {
    if (!feature.ready || feature.place !== place) return []
    if (audience !== 'everyone' && !viewer) return []
    if (audience === 'admins' && !viewer?.isAdmin) return []
    if (typeof href === 'string') return [{ label, href }]
    return viewer ? [{ label, href: href(viewer.accountId) }] : []
  })
}
