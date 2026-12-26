'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, useEffect, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { Button, ButtonLink } from '@/components/button/button'
import { CancelListing } from '@/components/cancel-listing/cancel-listing'
import { Dialog } from '@/components/dialog/dialog'
import { SelectField, TextArea, TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { PhotoPicker } from '@/components/photo-picker/photo-picker'
import type { ListingIn, ListingOut } from '@/lib/api/generated/types.gen'
import { readListing, saveListing } from '@/lib/api/listings'
import { categories } from '@/lib/categories'
import { formatPrice, formatTime } from '@/lib/format'
import styles from './edit-listing.module.css'
import { lengths } from './listing-form'
import { draftFrom, localTime, type Typed, typedFrom } from './typed-draft'

type Errors = Partial<Record<keyof ListingIn | 'photos', string>>

const statuses = {
  scheduled: 'Scheduled',
  live: 'Live, no bids',
  sold: 'Sold',
  unsold: 'Unsold',
  cancelled: 'Cancelled',
} satisfies Record<ListingOut['status'], string>

const locked =
  'The starting price, start time and length are fixed once a listing is live. To change them, cancel and list again.'

/** The price, length and start as the listing has them, in the form's words. */
function termsOf(listing: ListingOut): Pick<Typed, 'price' | 'length' | 'start' | 'time'> {
  return {
    price: formatPrice(listing.starting_price_cents),
    length: String(listing.length_days),
    start: 'set',
    time: localTime(listing.starts_at),
  }
}

interface Props {
  /** The listing as it was read. */
  listing: ListingOut
  /** The session's. */
  csrfToken: string
}

/** Changes a published listing until its first bid. Nothing is saved until Save changes. */
export function EditListing({ listing: first, csrfToken }: Props) {
  const router = useRouter()
  const [listing, setListing] = useState(first)
  const [typed, setTyped] = useState<Typed>({ ...typedFrom(first), time: '' })
  const [errors, setErrors] = useState<Errors>({})
  const [problem, setProblem] = useState<string>()
  const [refusal, setRefusal] = useState<string>()
  const [saved, setSaved] = useState(false)
  const [busy, setBusy] = useState(false)
  const form = useRef<HTMLFormElement>(null)

  // After the first render, because the server writes the page without knowing the time zone.
  const startsAt = useRef(first.starts_at)
  const latest = useRef(typed)
  const [hasZone, setHasZone] = useState(false)
  useEffect(() => {
    latest.current = { ...latest.current, time: localTime(startsAt.current) }
    setTyped(latest.current)
    setHasZone(true)
  }, [])

  function edit(change: Partial<Typed>) {
    setTyped((now) => ({ ...now, ...change }))
    setSaved(false)
  }

  /** What is sent. Locked terms go back as the listing has them. */
  function sent(): ListingIn {
    const draft = draftFrom(typed)
    const terms = listing.terms_locked
      ? {
          starting_price_cents: listing.starting_price_cents,
          length_days: listing.length_days,
          starts_at: listing.starts_at,
        }
      : {}
    // An empty field goes as null, so that the API refuses it with its message.
    return { ...draft, ...terms } as ListingIn
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setSaved(false)
    setProblem(undefined)
    const answer = await saveListing(listing.id, csrfToken, sent())
    if (answer.ok) {
      setListing(answer.data)
      setErrors({})
      setSaved(true)
      // My listings and the Back button would otherwise show the listing as it was.
      router.refresh()
    } else if (answer.code === 'listing_has_bid') {
      setRefusal(answer.message)
    } else if (answer.code === 'terms_locked') {
      // It went Live while the form was open. What was typed in the other fields stays.
      const now = await readListing(listing.id)
      if (now.ok) {
        setListing(now.data)
        setTyped((was) => ({ ...was, ...termsOf(now.data) }))
      }
      setErrors({})
      setProblem(answer.message)
    } else if (Object.keys(answer.fields).length > 0) {
      flushSync(() => setErrors(answer.fields))
      // The first field with a message, which can be far above the button.
      form.current?.querySelector<HTMLElement>('[aria-describedby*="-error"]')?.focus()
    } else {
      setProblem(answer.message)
    }
    setBusy(false)
  }

  /** What a field shows. */
  function field(name: keyof ListingIn, value: string, hint?: string) {
    return { error: errors[name], hint, value }
  }

  const isLocked = listing.terms_locked
  const startTime = isLocked ? (
    // Read like every other time, as the mockup's s-edit draws it (REQ-13 AC2, BUG-121).
    <TextField
      label="Start time"
      disabled
      value={hasZone ? formatTime(listing.starts_at) : ''}
      readOnly
    />
  ) : (
    <TextField
      label="Start time"
      type="datetime-local"
      // Without it, the year takes six digits.
      max="9999-12-31T23:59"
      {...field('starts_at', typed.time, 'Within the next 7 days.')}
      onChange={(event) => edit({ time: event.target.value })}
    />
  )
  return (
    <>
      <p className={styles.sub}>
        {listing.title} · {statuses[listing.status]}
      </p>
      <form ref={form} onSubmit={submit} noValidate autoComplete="off">
        <PhotoPicker
          listingId={listing.id}
          photos={listing.photos}
          csrfToken={csrfToken}
          error={errors.photos}
          onChange={() => setErrors((now) => ({ ...now, photos: undefined }))}
        />
        <TextField
          label="Title"
          // No hints under Title, Description or Location, as s-edit draws them (BUG-125).
          {...field('title', typed.title)}
          onChange={(event) => edit({ title: event.target.value })}
        />
        <TextArea
          label="Description"
          {...field('description', typed.description)}
          onChange={(event) => edit({ description: event.target.value })}
        />
        <div className={styles.two}>
          <SelectField
            label="Category"
            {...field('category', typed.category)}
            onChange={(event) => edit({ category: event.target.value })}
          >
            {categories.map((category) => (
              <option key={category}>{category}</option>
            ))}
          </SelectField>
          <TextField
            label="Location"
            {...field('location', typed.location)}
            onChange={(event) => edit({ location: event.target.value })}
          />
          <TextField
            label="Starting price"
            inputMode="decimal"
            disabled={isLocked}
            {...field('starting_price_cents', typed.price, isLocked ? undefined : '$1 to $10,000.')}
            onChange={(event) => edit({ price: event.target.value })}
          />
          <SelectField
            label="Length"
            disabled={isLocked}
            {...field('length_days', typed.length)}
            onChange={(event) => edit({ length: event.target.value })}
          >
            {lengths.map((days) => (
              <option key={days} value={days}>
                {days === 1 ? '1 day' : `${days} days`}
              </option>
            ))}
          </SelectField>
          {/* Locked, it sits in the grid's left column, as the mockup's s-edit draws it. */}
          {isLocked && startTime}
        </div>
        {!isLocked && (
          <fieldset className={styles.start}>
            <legend className={styles.legend}>Start</legend>
            {(
              [
                ['now', 'Now'],
                ['set', 'At a set time'],
              ] as const
            ).map(([value, label]) => (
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
        )}
        {!isLocked && typed.start === 'set' && startTime}
        {isLocked && <p className={styles.hint}>{locked}</p>}
        {problem && <Message kind="bad">{problem}</Message>}
        {saved && <Message kind="good">Changes saved.</Message>}
        <div className={styles.actions}>
          <Button type="submit" kind="primary" busy={busy}>
            Save changes
          </Button>
          {/* Beside Save changes, as the mockup's s-edit draws it. */}
          {(listing.status === 'scheduled' || listing.status === 'live') && (
            <CancelListing
              id={listing.id}
              title={listing.title}
              lotNumber={listing.lot_number}
              csrfToken={csrfToken}
              label="Cancel listing"
              doneHref="/my-listings"
            />
          )}
        </div>
      </form>
      {refusal && (
        <Dialog title="Changes not saved" onClose={() => setRefusal(undefined)}>
          <Message kind="bad" icon="lock">
            {refusal}
          </Message>
          <div className={styles.actions}>
            {/* A whole page load: the lot's own address shows it over the catalog. */}
            <ButtonLink
              kind="primary"
              href={`/lots/${listing.lot_number}`}
              onClick={(event) => {
                event.preventDefault()
                // eslint-disable-next-line @next/next/no-location-assign-relative-destination
                window.location.assign(`/lots/${listing.lot_number}`)
              }}
            >
              View lot
            </ButtonLink>
          </div>
        </Dialog>
      )}
    </>
  )
}
