'use client'

import styles from './lot-photos.module.css'

interface Props {
  src: string
  /** Also shown in its place when the photo fails to load. */
  alt: string
  failed: boolean
  onFail: (src: string) => void
  /** Sizes the photo, or the description in its place. */
  className: string
}

/** One of a lot's photos, or its description when the file does not load. */
export function Photo({ src, alt, failed, onFail, className }: Props) {
  if (failed) {
    return (
      <div className={className}>
        <p className={styles.missing}>{alt}</p>
      </div>
    )
  }
  return (
    <img
      key={src}
      src={src}
      alt={alt}
      className={className}
      draggable={false}
      onError={() => onFail(src)}
      onLoad={(event) => markShape(event.currentTarget)}
      // It may have loaded or failed before the page came to life, when no event is heard.
      ref={(image) => {
        if (!image?.complete) return
        if (image.naturalWidth === 0) onFail(src)
        else markShape(image)
      }}
    />
  )
}

/**
 * Marks a loaded photo whose own shape is not the 4:3 of the places it fills, so the stylesheet can
 * show the whole of it (BUG-146). Each file has its own element, keyed by its address.
 */
function markShape(image: HTMLImageElement) {
  const isFourByThree = Math.abs(image.naturalWidth / image.naturalHeight - 4 / 3) < 0.01
  image.dataset.shape = isFourByThree ? 'four-by-three' : 'other'
}

/** What a photo shows, for those who cannot see it. */
export function describe(title: string, index: number, count: number) {
  return count > 1 ? `${title}, photo ${index + 1} of ${count}` : title
}
