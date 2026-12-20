import { Button, ButtonLink } from '@/components/button/button'
import styles from './pager.module.css'

interface Props {
  page: number
  pages: number
  /** The address of a page. */
  href: (page: number) => string
}

/** The way to the previous and next pages of a list. One page needs none. */
export function Pager({ page, pages, href }: Props) {
  if (pages <= 1) return null
  return (
    <nav className={styles.pager} aria-label="Pages">
      {page > 1 ? <ButtonLink href={href(page - 1)}>Previous</ButtonLink> : <Button disabled>Previous</Button>}
      <span>
        Page {page} of {pages}
      </span>
      {page < pages ? <ButtonLink href={href(page + 1)}>Next</ButtonLink> : <Button disabled>Next</Button>}
    </nav>
  )
}
