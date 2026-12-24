// Every price, time and time left is written here, as REQ-13 says.

const dollars = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
  trailingZeroDisplay: 'stripIfInteger',
})

/** Cents as dollars: $1,234.50, and $129,500 when there are no cents. */
export function formatPrice(cents: number) {
  return dollars.format(cents / 100)
}

/** A time like Dec 20, 7:05 PM EST. The zone is this device's own unless one is named. */
export function formatTime(time: string, timeZone?: string) {
  const text = new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    timeZoneName: 'short',
    timeZone,
  }).format(new Date(time))
  // Some engines put a narrow space before AM and PM.
  return text.replaceAll('\u202f', ' ')
}

/** Whole seconds as 2d 4h, 02h 25m 37s, 12m 30s or 45s (REQ-26). */
export function formatTimeLeft(seconds: number) {
  if (seconds <= 0) return '0s'
  const days = Math.floor(seconds / 86_400)
  const hours = Math.floor(seconds / 3600) % 24
  const minutes = Math.floor(seconds / 60) % 60
  const two = (count: number) => String(count).padStart(2, '0')
  if (days > 0) return `${days}d ${hours}h`
  if (hours > 0) return `${two(hours)}h ${two(minutes)}m ${two(seconds % 60)}s`
  if (minutes > 0) return `${minutes}m ${two(seconds % 60)}s`
  return `${seconds}s`
}

const months = new Intl.DateTimeFormat('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' })

/** A month the API gives as 2026-12, as Dec 2026. */
export function formatMonth(month: string) {
  return months.format(new Date(`${month}-01T00:00:00Z`))
}

const stars = new Intl.NumberFormat('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

/** An average rating to one decimal place: 4.8. */
export function formatStars(average: number) {
  return stars.format(average)
}
