'use client'

import { useRouter } from 'next/navigation'
import { type FormEvent, type KeyboardEvent, type ReactNode, useId, useRef, useState } from 'react'
import { Button } from '@/components/button/button'
import { SelectField, TextField } from '@/components/field/field'
import { Icon } from '@/components/icon/icon'
import { tryLots } from '@/lib/api/lots'
import { type Category, categories, categoryIcons } from '@/lib/categories'
import { formatPrice } from '@/lib/format'
import styles from './catalog-controls.module.css'
import { cents, firstView, lotsQuery, panelFilters, shows, sorts, type View, viewHref } from './view'

const typedFrom = (price: number | null) => (price === null ? '' : formatPrice(price))

interface Props {
  view: View
  /** The view's heading, at the start of the line that holds Filters and the sort menu. */
  heading: ReactNode
  /** What follows them on that line, such as Clear filters. */
  after?: ReactNode
}

/**
 * The heading's line, with Filters and the sort menu, then the category row: the same for everyone
 * on every view (REQ-28). Each choice goes to the address of its view. Give it a `key` of that
 * address, so that Back and Forward show what the address holds, and the panel starts closed.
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
    go(next)
  }

  function clear() {
    go({ ...view, show: firstView.show, showChosen: false, lowest: null, highest: null })
  }

  function close(event: KeyboardEvent) {
    if (event.key !== 'Escape' || !isOpen) return
    event.preventDefault()
    setIsOpen(false)
    button.current?.focus()
  }

  const count = panelFilters(view)
  return (
    <>
      <div className={styles.line}>
        {heading}
        <div className={styles.tools} onKeyDown={close}>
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
          {isOpen && (
            <div id={panelId} className={styles.panel} role="dialog" aria-label="Filters">
              <h2 className={styles.panelTitle}>Filters</h2>
              {/* Enter in a price takes the filters, as Apply does. */}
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
            </div>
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
