import { type ComponentProps, type ReactNode, useId } from 'react'
import { Icon } from '@/components/icon/icon'
import styles from './field.module.css'

interface Words {
  label: string
  /** Help for the value. It goes while an error shows, which takes its place (BUG-33). */
  hint?: string
  /**
   * Help that stays beside an error, after it, as the mockup's a-remove draws it (BUG-228). Without
   * an error it follows the hint.
   */
  lastingHint?: string
  /** What is wrong with the value. It shows beside the field until it is taken away. */
  error?: string
}

type Props<Tag extends 'input' | 'select' | 'textarea'> = Words &
  Omit<ComponentProps<Tag>, 'id' | 'className'>

/** Ties a control to its label, hint and error. */
function useField({ label, hint, lastingHint, error }: Words) {
  const id = useId()
  const help = [error ? undefined : hint, lastingHint].filter(Boolean).join(' ')
  const hintId = help && `${id}-hint`
  const errorId = error && `${id}-error`
  const control = {
    id,
    className: styles.control,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': [errorId, hintId].filter(Boolean).join(' ') || undefined,
  }
  const frame = (children: ReactNode) => (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      {children}
      {error && (
        <p id={errorId} className={styles.error}>
          <Icon name="warn" />
          {error}
        </p>
      )}
      {help && (
        <p id={hintId} className={styles.hint}>
          {help}
        </p>
      )}
    </div>
  )
  return { control, frame }
}

export function TextField({ label, hint, lastingHint, error, ...input }: Props<'input'>) {
  const { control, frame } = useField({ label, hint, lastingHint, error })
  return frame(<input {...input} {...control} />)
}

export function TextArea({ label, hint, lastingHint, error, ...area }: Props<'textarea'>) {
  const { control, frame } = useField({ label, hint, lastingHint, error })
  return frame(<textarea rows={4} {...area} {...control} />)
}

/** A choice from a list. Its children are the `<option>`s. */
export function SelectField({ label, hint, lastingHint, error, ...select }: Props<'select'>) {
  const { control, frame } = useField({ label, hint, lastingHint, error })
  return frame(<select {...select} {...control} />)
}
