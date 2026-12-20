import type { LotCardOut } from '@/lib/api/generated/types.gen'
import { Tag } from './tag'

const tags = {
  scheduled: <Tag>Scheduled</Tag>,
  live: <Tag kind="good">Live</Tag>,
  sold: <Tag>Sold</Tag>,
  unsold: <Tag>Unsold</Tag>,
  cancelled: <Tag kind="bad">Cancelled</Tag>,
} satisfies Record<LotCardOut['status'], unknown>

/** A published listing's one status (REQ-2 AC3). */
export function StatusTag({ status }: { status: LotCardOut['status'] }) {
  return tags[status]
}
