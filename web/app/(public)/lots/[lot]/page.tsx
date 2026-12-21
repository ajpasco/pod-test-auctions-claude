import { Lot } from '@/components/lot-dialog/lot'
import BrowsePage from '../../page'

/** The lot's own address, opened directly: the same dialog, over the first page of the catalog. */
export default async function LotPage({ params }: { params: Promise<{ lot: string }> }) {
  return (
    <>
      {/* Only scenery while the lot is open, as the modal dialog already makes it for the
          browser. Hidden from assistive technology too, so the lot's title is named once. */}
      <div aria-hidden="true">
        <BrowsePage searchParams={Promise.resolve({})} />
      </div>
      <Lot number={(await params).lot} closeTo="/" />
    </>
  )
}
