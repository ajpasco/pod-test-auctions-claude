'use client'

import { useState } from 'react'
import { Button } from '@/components/button/button'
import { Icon } from '@/components/icon/icon'
import styles from './copy-code.module.css'

interface Props {
  /** What the code is, such as "Receipt code". It names the code and its button. */
  label: string
  code: string
}

/** A code under its label, with a button that copies it and then says so. */
export function CopyCode({ label, code }: Props) {
  const [copied, setCopied] = useState(false)
  // Without the clipboard, the button keeps its first words and the code can still be selected.
  const copy = () => navigator.clipboard.writeText(code).then(() => setCopied(true), () => setCopied(false))
  return (
    <div className={styles.copy}>
      <p className={styles.label}>{label}</p>
      <div className={styles.row}>
        <code className={styles.code} data-testid={label.toLowerCase().replaceAll(' ', '-')}>
          {code}
        </code>
        <Button onClick={copy} aria-label={copied ? `${label} copied` : `Copy ${label.toLowerCase()}`}>
          <Icon name={copied ? 'check' : 'copy'} />
          {copied ? 'Copied' : 'Copy'}
        </Button>
      </div>
    </div>
  )
}
