import { headers } from 'next/headers'
import { notFound } from 'next/navigation'
import { getLot } from '@/lib/api/lots'
import { getSession } from '@/lib/api/session'
import { env } from '@/lib/env'
import { LotDialog } from './lot-dialog'

interface Props {
  /** As it is in the address. */
  number: string
  /** Where closing leads when the lot was not opened from a page of the app. */
  closeTo?: string
}

/** Loads a lot for the person asking and opens its dialog. */
export async function Lot({ number, closeTo }: Props) {
  const cookie = (await headers()).get('cookie') ?? ''
  const { API_INTERNAL_URL } = env()
  const [lot, session] = await Promise.all([
    getLot(API_INTERNAL_URL, cookie, number),
    getSession(API_INTERNAL_URL, cookie),
  ])
  if (!lot) notFound()
  return <LotDialog lot={lot} session={session} closeTo={closeTo} />
}
