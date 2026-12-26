import type { View } from '@/components/catalog-controls/view'
import { isFiltered } from '@/components/catalog-controls/view'
import buttonStyles from '@/components/button/button.module.css'
import type { FeaturedOut } from '@/lib/api/generated/types.gen'
import { FeaturedBanner } from './featured-banner'
import styles from './featured-banner.module.css'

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

/** A blank line: as tall as a line of its text, with no words. */
const blank = '\u00a0'

/**
 * The banner's place while its lots load, so that the page below does not move when it comes
 * (BUG-119). Empty and unseen: the banner's own parts and rules, with a blank line for each line of
 * text and two for the title, which is what the first sample lot takes on a phone.
 */
export function FeaturedSpace() {
  return (
    <div className={`${styles.banner} ${styles.space}`} aria-hidden="true">
      <div className={styles.photo} />
      <div className={styles.copy}>
        <p className={styles.label}>{blank}</p>
        <p className={styles.title}>
          {blank}
          <br />
          {blank}
        </p>
        <dl className={styles.numbers}>
          <div>
            <dt>{blank}</dt>
            <dd>{blank}</dd>
          </div>
        </dl>
        <div className={styles.actions}>
          <span className={buttonStyles.button}>{blank}</span>
        </div>
      </div>
    </div>
  )
}
