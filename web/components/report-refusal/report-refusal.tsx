import { formatTime } from '@/lib/format'
import styles from './report-refusal.module.css'

interface Props {
  /** From the API's refusal. Without it there is nothing to report (rule 19). */
  supportEmail: string
  lotNumber: number | null
  title: string
  /** When the refusal was shown, as an ISO time. */
  shownAt: string
  /** The message the bidder was shown. Never the maximum (REQ-18 AC4). */
  message: string
}

/** Lines in an email address's subject and body are CRLF, each part percent-encoded (RFC 6068). */
function mailto(address: string, subject: string, body: string) {
  const encode = (text: string) => encodeURIComponent(text.replace(/\r?\n/g, '\r\n'))
  return `mailto:${address}?subject=${encode(subject)}&body=${encode(body)}`
}

/** The support address as text, and a link that writes the report in the bidder's email app. */
export function ReportRefusal({ supportEmail, lotNumber, title, shownAt, message }: Props) {
  const subject = `Refused bid on lot ${lotNumber}`
  const body = `Lot ${lotNumber}, ${title}.\nRefused ${formatTime(shownAt)}: ${message}`
  return (
    <p className={styles.report}>
      Think this is wrong? Write to <span className={styles.address}>{supportEmail}</span> or{' '}
      <a href={mailto(supportEmail, subject, body)}>Report a problem</a>
    </p>
  )
}
