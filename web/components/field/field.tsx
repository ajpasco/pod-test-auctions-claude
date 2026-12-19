import { type ComponentProps, type ReactNode, useId } from 'react'
import { Icon } from '@/components/icon/icon'
import styles from './field.module.css'

interface Words {
  label: string
  hint?: string
  /** What is wrong with the value. It shows beside the field until it is taken away. */
  error?: string
}

type Props<Tag extends 'input' | 'select' | 'textarea'> = Words &
  Omit<ComponentProps<Tag>, 'id' | 'className'>

/** Ties a control to its label, hint and error. */
function useField({ label, hint, error }: Words) {
  const id = useId()
  const hintId = hint && `${id}-hint`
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
      {hint && (
        <p id={hintId} className={styles.hint}>
          {hint}
        </p>
      )}
      {error && (
        <p id={errorId} className={styles.error}>
          <Icon name="warn" />
          {error}
        </p>
      )}
    </div>
  )
  return { control, frame }
}

export function TextField({ label, hint, error, ...input }: Props<'input'>) {
  const { control, frame } = useField({ label, hint, error })
  return frame(<input {...input} {...control} />)
}

export function TextArea({ label, hint, error, ...area }: Props<'textarea'>) {
  const { control, frame } = useField({ label, hint, error })
  return frame(<textarea rows={4} {...area} {...control} />)
}

/** A choice from a list. Its children are the `<option>`s. */
export function SelectField({ label, hint, error, ...select }: Props<'select'>) {
  const { control, frame } = useField({ label, hint, error })
  return frame(<select {...select} {...control} />)
}
