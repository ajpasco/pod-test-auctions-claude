'use client'

import { useRouter } from 'next/navigation'
import { type FocusEvent, type KeyboardEvent, useRef, useState } from 'react'
import { SelectField, TextField } from '@/components/field/field'
import { Icon } from '@/components/icon/icon'
import { tryLots } from '@/lib/api/lots'
import { type Category, categories, categoryIcons } from '@/lib/categories'
import { formatPrice } from '@/lib/format'
import styles from './catalog-controls.module.css'
import { cents, lotsQuery, shows, sorts, type View, viewHref } from './view'

const typedFrom = (price: number | null) => (price === null ? '' : formatPrice(price))

/**
 * The category row, Show, Sort by and the price bounds, the same for everyone on every view. Each
 * choice goes to the address of its view. Give it a `key` of that address, so that Back and Forward
 * show what the address holds.
 */
export function CatalogControls({ view }: { view: View }) {
  const router = useRouter()
  const root = useRef<HTMLDivElement>(null)
  const [lowest, setLowest] = useState(typedFrom(view.lowest))
  const [highest, setHighest] = useState(typedFrom(view.highest))
  const [error, setError] = useState<string>()

  const typedChanged = lowest !== typedFrom(view.lowest) || highest !== typedFrom(view.highest)

  /** Goes to the view with these changes, and with the prices as typed if the API takes them. */
  async function go(changes: Partial<View>) {
    let next: View = { ...view, ...changes, page: 1 }
    if (typedChanged) {
      const [low, high] = [cents(lowest), cents(highest)]
      const answer = await tryLots({
        ...lotsQuery(next),
        lowest_price_cents: low,
        highest_price_cents: high,
      })
      // The last results stay, and so does what was typed.
      if (!answer.ok) return setError(answer.message)
      next = { ...next, lowest: low as number | null, highest: high as number | null }
    }
    setError(undefined)
    router.push(viewHref(next))
  }

  function send(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key !== 'Enter') return
    event.preventDefault()
    void go({})
  }

  // A phone's number pad may have no Enter key. Another control here takes the prices with it.
  // Prices that are still the view's own leave nothing to take, so the page stays (BUG-98).
  function leave(event: FocusEvent<HTMLDivElement>) {
    if (!typedChanged || root.current?.contains(event.relatedTarget)) return
    void go({})
  }

  const choose = (category: Category | null) => () => void go({ category })
  return (
    <div ref={root}>
      <div className={styles.chips} role="group" aria-label="Category">
        {[null, ...categories].map((category) => (
          <button
            key={category ?? 'All items'}
            type="button"
            className={styles.chip}
            aria-pressed={view.category === category}
            onClick={choose(category)}
          >
            <Icon name={category ? categoryIcons[category] : 'grid'} />
            {category ?? 'All items'}
          </button>
        ))}
      </div>
      <div className={styles.controls}>
        <SelectField
          label="Show"
          value={view.show}
          onChange={(event) => void go({ show: event.target.value as View['show'] })}
        >
          {Object.entries(shows).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </SelectField>
        <SelectField
          label="Sort by"
          value={view.sort}
          onChange={(event) => void go({ sort: event.target.value as View['sort'] })}
        >
          {Object.entries(sorts).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </SelectField>
        {/* Enter in either field takes the prices. */}
        <div className={styles.prices} onKeyDown={send} onBlur={leave}>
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
      </div>
    </div>
  )
}
