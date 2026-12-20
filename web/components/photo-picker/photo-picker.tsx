'use client'

import { useRouter } from 'next/navigation'
import { useEffect, useEffectEvent, useId, useRef, useState } from 'react'
import { IconButton } from '@/components/button/icon-button'
import { Icon } from '@/components/icon/icon'
import { call } from '@/lib/api/client'
import { addPhoto, finishPhoto, readPhotos, removePhoto } from '@/lib/api/generated/sdk.gen'
import type { PhotoOut } from '@/lib/api/generated/types.gen'
import { photoType, sendPhoto } from '@/lib/api/listing-photos'
import { failed } from '@/lib/messages'
import styles from './photo-picker.module.css'

// The API says this about a file it refuses at once. A file refused later has only a state.
const wrongFile = 'Use JPEG, PNG or HEIC files up to 10 MB.'

interface Props {
  listingId: number
  /** The photos the listing has already. */
  photos: PhotoOut[]
  /** The session's. */
  csrfToken: string
  /** What the form says is wrong with the photos. */
  error?: string
  /** Called when a photo is added or removed, and when none is being checked any more. */
  onChange?: () => void
}

/** Adds and removes a listing's photos. Each change is saved at once. */
export function PhotoPicker({ listingId, photos: saved, csrfToken, error, onChange }: Props) {
  const router = useRouter()
  const id = useId()
  const [photos, setPhotos] = useState(saved)
  const [problems, setProblems] = useState<string[]>([])
  const [busy, setBusy] = useState(false)
  /** The photo whose file is on its way. */
  const [sending, setSending] = useState<number>()
  const files = useRef<HTMLInputElement>(null)
  const addButton = useRef<HTMLButtonElement>(null)

  const headers = { 'X-CSRF-Token': csrfToken }
  const photoPath = (photo: PhotoOut) => ({ listing_id: listingId, photo_id: photo.id })
  const drop = (gone: PhotoOut) => setPhotos((now) => now.filter(({ id }) => id !== gone.id))

  // Any change to the photos starts this again, so an answer from before it is never used.
  const waiting = photos.some((photo) => photo.state === 'checking' && photo.id !== sending)
  useEffect(() => {
    if (!waiting) return
    let current = true
    const timer = setInterval(async () => {
      const answer = await call((options) =>
        readPhotos({ ...options, path: { listing_id: listingId } }),
      )
      if (current && answer.ok) setPhotos(answer.data.photos)
    }, 1000)
    return () => {
      current = false
      clearInterval(timer)
    }
  }, [waiting, photos, listingId])

  const checking = photos.some(({ state }) => state === 'checking')
  const checked = useEffectEvent(() => onChange?.())
  useEffect(() => {
    if (!checking) checked()
  }, [checking])

  /** Adds one file. Returns what went wrong, if anything did. */
  async function addOne(file: File): Promise<{ code?: string; message: string } | undefined> {
    const type = photoType(file)
    const asked = await call((options) =>
      addPhoto({
        ...options,
        headers,
        path: { listing_id: listingId },
        body: { content_type: type, size_bytes: file.size },
      }),
    )
    if (!asked.ok) return asked
    const { photo, upload_url } = asked.data
    setSending(photo.id)
    setPhotos((now) => [...now.filter(({ id }) => id !== photo.id), photo])
    const path = photoPath(photo)
    const arrived =
      (await sendPhoto(upload_url, file, type)) &&
      (await call((options) => finishPhoto({ ...options, headers, path }))).ok
    if (!arrived) {
      await call((options) => removePhoto({ ...options, headers, path }))
      drop(photo)
    }
    setSending(undefined)
    return arrived ? undefined : { message: failed }
  }

  async function add(chosen: File[]) {
    onChange?.()
    setBusy(true)
    setProblems([])
    const found = new Set<string>()
    // One at a time, so the photos keep the order they were chosen in.
    for (const file of chosen) {
      const problem = await addOne(file)
      if (problem) setProblems([...found.add(problem.message)])
      if (problem?.code === 'too_many_photos') break
    }
    setBusy(false)
    // The Back button would otherwise return to the page as it first loaded.
    router.refresh()
  }

  async function remove(photo: PhotoOut) {
    onChange?.()
    setProblems([])
    const answer = await call((options) =>
      removePhoto({ ...options, headers, path: photoPath(photo) }),
    )
    // Already removed in another tab is removed too.
    if (!answer.ok && answer.code !== 'photo_not_found') return setProblems([answer.message])
    drop(photo)
    // The button that had the focus is gone.
    addButton.current?.focus()
    router.refresh()
  }

  const refused = photos.some(({ state }) => state === 'refused')
  const shown = [...new Set([...(refused ? [wrongFile] : []), ...problems, ...(error ? [error] : [])])]
  return (
    <fieldset className={styles.field}>
      <legend className={styles.legend}>Photos</legend>
      <ul className={styles.grid}>
        {photos.map((photo, index) => (
          <li key={photo.id} className={styles.photo}>
            {photo.copies && <img src={photo.copies.small_url} alt={`Photo ${index + 1}`} />}
            {photo.state === 'checking' && <p role="status">Adding photo {index + 1}</p>}
            {photo.state === 'refused' && <p>Photo {index + 1} can&apos;t be used</p>}
            {photo.id !== sending && (
              <div className={styles.remove}>
                <IconButton
                  icon="x"
                  label={`Remove photo ${index + 1}`}
                  onClick={() => remove(photo)}
                />
              </div>
            )}
          </li>
        ))}
        <li>
          <button
            ref={addButton}
            type="button"
            className={styles.add}
            aria-busy={busy || undefined}
            aria-disabled={busy || undefined}
            aria-describedby={shown.length > 0 ? `${id}-error ${id}-hint` : `${id}-hint`}
            onClick={() => !busy && files.current?.click()}
          >
            <Icon name="plus" />
            Add photos
          </button>
        </li>
      </ul>
      <input
        ref={files}
        type="file"
        hidden
        multiple
        accept="image/jpeg,image/png,image/heic,image/heif,.heic,.heif"
        onChange={(event) => {
          const chosen = [...(event.target.files ?? [])]
          // So that choosing the same file again counts as a change.
          event.target.value = ''
          void add(chosen)
        }}
      />
      <p id={`${id}-hint`} className={styles.hint}>
        1 to 8 photos. JPEG, PNG or HEIC, up to 10 MB each.
      </p>
      {shown.length > 0 && (
        <div id={`${id}-error`} role="alert">
          {shown.map((message) => (
            <p key={message} className={styles.error}>
              <Icon name="warn" />
              {message}
            </p>
          ))}
        </div>
      )}
    </fieldset>
  )
}
