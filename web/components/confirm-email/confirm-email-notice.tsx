import { Message } from '@/components/message/message'
import styles from './confirm-email-notice.module.css'
import { SendAgain } from './send-again'

/**
 * Stands in for whatever bids or sells, while the session's `email_confirmed` is false.
 * `csrfToken` is the session's.
 */
export function ConfirmEmailNotice({ csrfToken }: { csrfToken: string }) {
  return (
    <>
      <Message kind="warning" icon="mail">
        Confirm your email to bid or sell.
      </Message>
      <div className={styles.actions}>
        <SendAgain csrfToken={csrfToken} />
      </div>
    </>
  )
}
