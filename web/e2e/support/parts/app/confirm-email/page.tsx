import { ConfirmEmailNotice } from '@/components/confirm-email/confirm-email-notice'

/** The notice the sell page and the bid form show, until they are built. */
export default function NoticePage() {
  return (
    <main>
      <h1>Notice</h1>
      <ConfirmEmailNotice csrfToken="the-session's-own" />
    </main>
  )
}
