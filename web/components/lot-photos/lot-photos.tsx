'use client'

import { useState } from 'react'
import { IconButton } from '@/components/button/icon-button'
import { PhotoZoom } from '@/components/photo-zoom/photo-zoom'
import type { PhotoCopiesOut } from '@/lib/api/generated/types.gen'
import styles from './lot-photos.module.css'
import { describe, Photo } from './photo'
import { PhotoNav } from './photo-nav'

interface Props {
  photos: PhotoCopiesOut[]
  title: string
}

/**
 * A lot's photos, one at a time, with Zoom. It fills the photo's place in the lot, which holds the
 * heart too. Zoom shows the same photo, and the lot is on whichever photo zoom closed on.
 */
export function LotPhotos({ photos, title }: Props) {
  const [chosen, setChosen] = useState(0)
  const [failed, setFailed] = useState<ReadonlySet<string>>(new Set())
  const [zoomed, setZoomed] = useState(false)
  const count = photos.length
  const index = Math.min(chosen, count - 1)
  const { large_url: src } = photos[index]
  const alt = describe(title, index, count)

  const move = (step: number) => setChosen((index + step + count) % count)
  const fail = (url: string) => setFailed((before) => (before.has(url) ? before : new Set(before).add(url)))

  return (
    <>
      <Photo src={src} alt={alt} failed={failed.has(src)} onFail={fail} className={styles.image} />
      <PhotoNav index={index} count={count} onMove={move}>
        <span className={styles.round}>
          <IconButton icon="zoom" label="Zoom photo" onClick={() => setZoomed(true)} />
        </span>
      </PhotoNav>
      {zoomed && (
        <PhotoZoom
          title={title}
          index={index}
          count={count}
          photo={<Photo src={src} alt={alt} failed={failed.has(src)} onFail={fail} className={styles.large} />}
          onMove={move}
          onClose={() => setZoomed(false)}
        />
      )}
    </>
  )
}
