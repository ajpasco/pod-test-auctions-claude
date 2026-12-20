import { Lot } from '@/components/lot-dialog/lot'
import BrowsePage from '../../page'

/** The lot's own address, opened directly: the same dialog, over the first page of the catalog. */
export default async function LotPage({ params }: { params: Promise<{ lot: string }> }) {
  return (
    <>
      <BrowsePage searchParams={Promise.resolve({})} />
      <Lot number={(await params).lot} closeTo="/" />
    </>
  )
}
