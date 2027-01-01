'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, useEffect, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { Button } from '@/components/button/button'
import { SelectField, TextArea, TextField } from '@/components/field/field'
import { ListingPreview } from '@/components/listing-preview/listing-preview'
import { Message } from '@/components/message/message'
import { PhotoPicker } from '@/components/photo-picker/photo-picker'
import { call } from '@/lib/api/client'
import { previewDraft } from '@/lib/api/generated/sdk.gen'
import type { DraftIn, DraftOut } from '@/lib/api/generated/types.gen'
import { saveDraft } from '@/lib/api/listing-drafts'
import { categories } from '@/lib/categories'
import styles from './listing-form.module.css'
import { draftFrom, localTime, type Typed, typedFrom } from './typed-draft'

export const lengths: NonNullable<DraftIn['length_days']>[] = [1, 3, 5, 7]

const starts: [value: Typed['start'], label: string][] = [
  ['now', 'Now'],
  ['set', 'At a set time'],
]

type Errors = Partial<Record<keyof DraftIn | 'photos', string>>

/** The API's name for each thing typed. */
const names = {
  title: 'title',
  description: 'description',
  category: 'category',
  location: 'location',
  price: 'starting_price_cents',
  length: 'length_days',
  start: 'starts_at',
  time: 'starts_at',
} satisfies Record<keyof Typed, keyof DraftIn>

interface Props {
  /** The seller's draft as it was last saved. */
  draft: DraftOut
  /** The session's. */
  csrfToken: string
}

/** Describes an item for sale. What is typed is saved by itself, and Preview checks it all. */
export function ListingForm({ draft, csrfToken }: Props) {
  const router = useRouter()
  const [typed, setTyped] = useState<Typed>({ ...typedFrom(draft), time: '' })
  const [errors, setErrors] = useState<Errors>({})
  const [problem, setProblem] = useState<string>()
  const [busy, setBusy] = useState(false)
  const [preview, setPreview] = useState<DraftOut>()
  const form = useRef<HTMLFormElement>(null)

  /** What is typed now, for a save that starts later. */
  const latest = useRef(typed)
  /** The fields changed since the last save. */
  const changed = useRef(new Set<keyof DraftIn>())
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined)
  /** Saves go one at a time, so an older one never lands last. */
  const queue = useRef<Promise<unknown>>(Promise.resolve())
  /** The draft as it was last saved. A wrong value never replaces what is in it. */
  const last = useRef<DraftOut>(draft)

  // After the first render, because the server writes the page without knowing the time zone.
  const saved = useRef(draft.starts_at)
  useEffect(() => {
    if (!saved.current) return
    latest.current = { ...latest.current, time: localTime(saved.current) }
    setTyped(latest.current)
  }, [])

  function edit(change: Partial<Typed>) {
    latest.current = { ...latest.current, ...change }
    setTyped(latest.current)
    for (const name of Object.keys(change) as (keyof Typed)[]) changed.current.add(names[name])
    clearTimeout(timer.current)
    // Not stopped when the seller leaves for another page, so the last words are saved too.
    timer.current = setTimeout(() => void save(), 500)
  }

  /** Saves the form. Returns each wrong field's message, or nothing when the save failed. */
  async function save(): Promise<Errors | undefined> {
    clearTimeout(timer.current)
    const fields = changed.current
    changed.current = new Set()
    const saving = queue.current.then(async () => {
      const sent = draftFrom(latest.current)
      const result = await saveDraft(draft.id, csrfToken, sent, last.current)
      if (result.answer.ok) last.current = result.answer.data
      return { ...result, sent }
    })
    queue.current = saving
    const { answer, wrong, sent } = await saving
    if (!answer.ok) {
      for (const name of fields) changed.current.add(name)
      // A value saved before its rule, such as a location that is no city and state, is still
      // wrong when it is sent back, so its message goes beside its field (BUG-390).
      const named = Object.keys(answer.fields).length > 0
      if (named) setErrors((now) => ({ ...now, ...answer.fields }))
      setProblem(named ? undefined : answer.message)
      return undefined
    }
    setProblem(undefined)
    setErrors((now) => {
      const next: Errors = { ...now }
      for (const name of fields) {
        // A gap is wrong only once the seller asks for the preview. Then its message stays until it
        // is filled. A start with no time is a gap, and no start at all means now.
        const gap = name === 'starts_at' ? name in wrong : sent[name] === null
        next[name] = gap ? now[name] : wrong[name]
      }
      return next
    })
    // The Back button would otherwise return to the page as it first loaded.
    router.refresh()
    return wrong
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    const wrong = await save()
    if (wrong) {
      const answer = await call((options) =>
        previewDraft({ ...options, path: { listing_id: draft.id } }),
      )
      const found: Errors = answer.ok ? wrong : { ...answer.fields, ...wrong }
      if (Object.keys(found).length > 0) {
        flushSync(() => setErrors(found))
        // The first field with a message, which can be far above the button.
        form.current?.querySelector<HTMLElement>('[aria-describedby*="-error"]')?.focus()
      } else if (answer.ok) {
        setErrors({})
        setPreview(answer.data)
      } else {
        setProblem(answer.message)
      }
    }
    setBusy(false)
  }

  /** What a field shows. The message takes the hint's place. */
  function field(name: Exclude<keyof Typed, 'start'>, hint?: string) {
    const error = errors[names[name]]
    return { error, hint: error ? undefined : hint, value: typed[name] }
  }

  return (
    <>
      {/* The API's messages show beside the fields, not the browser's own. Without autoComplete,
          Firefox puts back old values after a reload. */}
      <form ref={form} onSubmit={submit} noValidate autoComplete="off">
        <PhotoPicker
          listingId={draft.id}
          photos={draft.photos}
          csrfToken={csrfToken}
          error={errors.photos}
          onChange={() => setErrors((now) => ({ ...now, photos: undefined }))}
        />
        <TextField
          label="Title"
          {...field('title', 'Up to 80 characters.')}
          onChange={(event) => edit({ title: event.target.value })}
        />
        <TextArea
          label="Description"
          {...field('description', 'Up to 2,000 characters.')}
          onChange={(event) => edit({ description: event.target.value })}
        />
        <div className={styles.two}>
          <SelectField
            label="Category"
            {...field('category')}
            onChange={(event) => edit({ category: event.target.value })}
          >
            <option value="">Choose</option>
            {categories.map((category) => (
              <option key={category}>{category}</option>
            ))}
          </SelectField>
          <TextField
            label="Location"
            {...field('location', 'City and state.')}
            onChange={(event) => edit({ location: event.target.value })}
          />
          <TextField
            label="Starting price"
            inputMode="decimal"
            {...field('price', '$1 to $10,000.')}
            onChange={(event) => edit({ price: event.target.value })}
          />
          <SelectField
            label="Length"
            {...field('length')}
            onChange={(event) => edit({ length: event.target.value })}
          >
            <option value="">Choose</option>
            {lengths.map((days) => (
              <option key={days} value={days}>
                {days === 1 ? '1 day' : `${days} days`}
              </option>
            ))}
          </SelectField>
        </div>
        <fieldset className={styles.start}>
          <legend className={styles.legend}>Start</legend>
          {starts.map(([value, label]) => (
            <label key={value} className={styles.choice}>
              <input
                type="radio"
                name="start"
                className={styles.radio}
                checked={typed.start === value}
                onChange={() => edit({ start: value })}
              />
              {label}
            </label>
          ))}
        </fieldset>
        {typed.start === 'set' && (
          <TextField
            label="Start time"
            type="datetime-local"
            // Without it, the year takes six digits.
            max="9999-12-31T23:59"
            {...field('time', 'Within the next 7 days.')}
            onChange={(event) => edit({ time: event.target.value })}
          />
        )}
        {problem && <Message kind="bad">{problem}</Message>}
        <div className={styles.actions}>
          <Button type="submit" kind="primary" busy={busy}>
            Preview
          </Button>
        </div>
      </form>
      {preview && (
        <ListingPreview
          draft={preview}
          csrfToken={csrfToken}
          onEdit={() => setPreview(undefined)}
        />
      )}
    </>
  )
}
