import { Lot } from '@/components/lot-dialog/lot'

/** A lot opened from a page of the app, which stays behind it. */
export default async function LotOverPage({ params }: { params: Promise<{ lot: string }> }) {
  return <Lot number={(await params).lot} />
}
