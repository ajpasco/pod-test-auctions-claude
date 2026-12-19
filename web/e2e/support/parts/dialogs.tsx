'use client'

import { useState } from 'react'
import { Button } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { TextField } from '@/components/field/field'

const lines = Array.from({ length: 60 }, (_, index) => `Line ${index + 1} of a long dialog.`)

export function Dialogs() {
  const [open, setOpen] = useState<'small' | 'lot' | null>(null)
  const close = () => setOpen(null)
  const content = (
    <>
      <TextField label="Your maximum" />
      {lines.map((line) => (
        <p key={line}>{line}</p>
      ))}
      <Button kind="primary">Confirm</Button>
    </>
  )
  return (
    <>
      <Button onClick={() => setOpen('small')}>Open small dialog</Button>
      <Button onClick={() => setOpen('lot')}>Open lot dialog</Button>
      {open === 'small' && (
        <Dialog title="Small dialog" onClose={close}>
          {content}
        </Dialog>
      )}
      {open === 'lot' && (
        <Dialog size="lot" title="Lot dialog" onClose={close}>
          {content}
        </Dialog>
      )}
    </>
  )
}
