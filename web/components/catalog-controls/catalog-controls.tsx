'use client'

import { useRouter } from 'next/navigation'
import { flushSync } from 'react-dom'
import { type FormEvent, type ReactNode, useEffect, useId, useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { SelectField, TextField } from '@/components/field/field'
import { Icon } from '@/components/icon/icon'
import { tryLots } from '@/lib/api/lots'
import { type Category, categories, categoryIcons } from '@/lib/categories'
import { formatPrice } from '@/lib/format'
import styles from './catalog-controls.module.css'
import { cents, firstView, lotsQuery, panelFilters, shows, sorts, type View, viewHref } from './view'

const typedFrom = (price: number | null) => (price === null ? '' : formatPrice(price))

/** The panel's fields: Show, whether it was chosen, and the prices as typed. */
type Fields = [View['show'], boolean, string, string]
const fieldsOf = (view: View): Fields => [view.show, view.showChosen, typedFrom(view.lowest), typedFrom(view.highest)]
const same = (one: Fields, other: Fields) => one.every((field, at) => field === other[at])

interface Props {
  view: View
  /** The view's heading, at the start of the line that holds Filters and the sort menu. */
  heading: ReactNode
  /** What follows them on that line, such as Clear filters. */
  after?: ReactNode
}

/**
 * The heading's line, with Filters and the sort menu, then the category row: the same for everyone
 * on every view (REQ-28). Each choice goes to the address of its view. A new address, after Back
 * and Forward too, fills the panel's fields and closes it, unless something was typed there since
 * the fields were last sent: an earlier choice arriving late then keeps what was typed (BUG-111).
 */
export function CatalogControls({ view, heading, after }: Props) {
  const router = useRouter()
  const button = useRef<HTMLButtonElement>(null)
  const panelId = useId()
  const [isOpen, setIsOpen] = useState(false)
  const [show, setShow] = useState(view.show)
  const [isShowChosen, setIsShowChosen] = useState(view.showChosen)
  const [lowest, setLowest] = useState(typedFrom(view.lowest))
  const [highest, setHighest] = useState(typedFrom(view.highest))
  const [error, setError] = useState<string>()
  // The fields last sent or shown from the address, and the address they were shown from.
  const [sent, setSent] = useState(fieldsOf(view))
  const address = viewHref(view)
  const [arrived, setArrived] = useState(address)
  if (address !== arrived) {
    const next = fieldsOf(view)
    setArrived(address)
    setSent(next)
    if (same([show, isShowChosen, lowest, highest], sent)) {
      setShow(next[0])
      setIsShowChosen(next[1])
      setLowest(next[2])
      setHighest(next[3])
      setIsOpen(false)
      setError(undefined)
    }
  }
  // Each choice is numbered, so that one still being checked never undoes a later one (BUG-205).
  const latest = useRef(0)

  function go(next: View) {
    latest.current++
    router.push(viewHref({ ...next, page: 1 }))
  }

  /** Takes the panel's filters, with the prices as typed if the API takes them. */
  async function apply(event: FormEvent) {
    event.preventDefault()
    const asked = ++latest.current
    let next: View = { ...view, show, showChosen: isShowChosen, page: 1 }
    if (lowest !== typedFrom(view.lowest) || highest !== typedFrom(view.highest)) {
      const [low, high] = [cents(lowest), cents(highest)]
      const answer = await tryLots({ ...lotsQuery(next), lowest_price_cents: low, highest_price_cents: high })
      if (asked !== latest.current) return
      // The last results stay, and so does what was typed.
      if (!answer.ok) return setError(answer.message)
      next = { ...next, lowest: low as number | null, highest: high as number | null }
    }
    // Even when the address stays the same, the message goes (BUG-204).
    setError(undefined)
    setSent([show, isShowChosen, lowest, highest])
    go(next)
  }

  function clear() {
    const cleared: View = { ...view, show: firstView.show, showChosen: false, lowest: null, highest: null }
    // What was typed and its message go too, and the panel closes, even when the address stays the
    // same (BUG-230). The cleared fields count as sent, so the new address fills them in.
    const fields = fieldsOf(cleared)
    setShow(fields[0])
    setIsShowChosen(fields[1])
    setLowest(fields[2])
    setHighest(fields[3])
    setSent(fields)
    setError(undefined)
    close()
    go(cleared)
  }

  function close() {
    // Closed first, so that focus does not stay on a field that is going.
    flushSync(() => setIsOpen(false))
    button.current?.focus()
  }

  // Escape closes the panel wherever the focus is, as Safari leaves it on the page after a click on
  // Filters (BUG-231), unless a modal dialog over the page takes it.
  useEffect(() => {
    if (!isOpen) return
    function escape(event: globalThis.KeyboardEvent) {
      if (event.key !== 'Escape' || event.defaultPrevented || document.querySelector('dialog:modal')) return
      event.preventDefault()
      close()
    }
    document.addEventListener('keydown', escape)
    return () => document.removeEventListener('keydown', escape)
  }, [isOpen])

  // Focus that lands on a control under the open panel, from Tab, Shift+Tab or anywhere else,
  // closes it, so the focus can be seen (BUG-297). Its 3-pixel outline, 3 pixels out, counts. What
  // was typed stays, for the panel to show when it opens again.
  useEffect(() => {
    if (!isOpen) return
    function landed({ target }: FocusEvent) {
      const panel = document.getElementById(panelId)
      if (!panel || !(target instanceof Element) || panel.contains(target)) return
      const [over, under, ring] = [panel.getBoundingClientRect(), target.getBoundingClientRect(), 6]
      const covered =
        under.left - ring < over.right &&
        over.left < under.right + ring &&
        under.top - ring < over.bottom &&
        over.top < under.bottom + ring
      if (covered) setIsOpen(false)
    }
    document.addEventListener('focusin', landed)
    return () => document.removeEventListener('focusin', landed)
  }, [isOpen, panelId])

  // The panel's fields. Enter in a price takes them, as Apply does.
  const fields = (
    <form onSubmit={apply} noValidate>
      <SelectField
        label="Show"
        value={show}
        onChange={(event) => {
          setShow(event.target.value as View['show'])
          setIsShowChosen(true)
        }}
      >
        {Object.entries(shows).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </SelectField>
      <div className={styles.prices}>
        <TextField
          label="Lowest price"
          inputMode="decimal"
          enterKeyHint="search"
          placeholder="Any"
          value={lowest}
          error={error}
          onChange={(event) => setLowest(event.target.value)}
        />
        <TextField
          label="Highest price"
          inputMode="decimal"
          enterKeyHint="search"
          placeholder="Any"
          value={highest}
          onChange={(event) => setHighest(event.target.value)}
        />
      </div>
      <div className={styles.actions}>
        <Button kind="primary" type="submit">
          Apply
        </Button>
        <Button onClick={clear}>Clear filters</Button>
      </div>
    </form>
  )

  const count = panelFilters(view)
  return (
    <>
      <div className={styles.line}>
        {heading}
        <div className={styles.tools}>
          <button
            ref={button}
            type="button"
            className={styles.pill}
            aria-expanded={isOpen}
            aria-controls={isOpen ? panelId : undefined}
            onClick={() => setIsOpen(!isOpen)}
          >
            <Icon name="sliders" />
            {count ? `Filters · ${count}` : 'Filters'}
          </button>
          <div className={styles.pill}>
            <Icon name="sort" />
            <select
              aria-label="Sort by"
              value={view.sort}
              onChange={(event) => go({ ...view, sort: event.target.value as View['sort'] })}
            >
              {Object.entries(sorts).map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
            <Icon name="chev" />
          </div>
          {/* Hung from the button at every width, as b-filter-error draws it, and placed by the
              stylesheet, so that what was typed stays as the width changes (BUG-292). */}
          {isOpen && (
            <Dialog title="Filters" id={panelId} modal={false} className={styles.panel} onClose={close}>
              {fields}
            </Dialog>
          )}
        </div>
        {after}
      </div>
      <div className={styles.chips} role="group" aria-label="Category">
        {[null, ...categories].map((category: Category | null) => (
          <button
            key={category ?? 'All items'}
            type="button"
            className={styles.chip}
            aria-pressed={view.category === category}
            onClick={() => go({ ...view, category })}
          >
            <Icon name={category ? categoryIcons[category] : 'grid'} />
            {category ?? 'All items'}
          </button>
        ))}
      </div>
    </>
  )
}
