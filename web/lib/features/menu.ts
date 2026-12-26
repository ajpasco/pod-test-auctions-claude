import type { Feature, Viewer } from './feature.ts'

export interface MenuItem {
  label: string
  href: string
  icon?: Feature['icon']
}

/** The entries of one menu that are ready and meant for this person, in the order given. */
export function menu(
  features: readonly Feature[],
  place: Feature['place'],
  viewer: Viewer,
): MenuItem[] {
  return features.flatMap(({ label, href, audience, icon, ...feature }) => {
    if (!feature.ready || feature.place !== place) return []
    if (audience !== 'everyone' && !viewer) return []
    if (audience === 'admins' && !viewer?.isAdmin) return []
    const shown = icon ? { label, icon } : { label }
    if (typeof href === 'string') return [{ ...shown, href }]
    return viewer ? [{ ...shown, href: href(viewer.accountId) }] : []
  })
}
