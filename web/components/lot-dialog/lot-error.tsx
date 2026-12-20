'use client'

import * as Sentry from '@sentry/nextjs'
import { useEffect } from 'react'
import { Button } from '@/components/button/button'
import { Dialog } from '@/components/dialog/dialog'
import { Message } from '@/components/message/message'
import { failed } from '@/lib/messages'
import { useClose } from './use-close'

interface Props {
  error: Error & { digest?: string }
  /** Asks the server for the lot again. */
  retry: () => void
}

/** Stands in for a lot that could not be loaded. */
export function LotError({ error, retry }: Props) {
  const close = useClose()
  useEffect(() => {
    Sentry.captureException(error)
  }, [error])
  return (
    <Dialog title="Lot not loaded" onClose={close}>
      <Message kind="bad">{failed}</Message>
      <Button kind="primary" onClick={retry}>
        Try again
      </Button>
    </Dialog>
  )
}
