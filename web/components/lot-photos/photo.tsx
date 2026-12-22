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
      // It may have failed before the page came to life, when no error event is heard.
      ref={(image) => {
        if (image?.complete && image.naturalWidth === 0) onFail(src)
      }}
    />
  )
}

/** What a photo shows, for those who cannot see it. */
export function describe(title: string, index: number, count: number) {
  return count > 1 ? `${title}, photo ${index + 1} of ${count}` : title
}
