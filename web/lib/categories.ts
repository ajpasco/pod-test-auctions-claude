import type { IconName } from '@/components/icon/icon'
import type { LotOut } from '@/lib/api/generated/types.gen'

/** A category as the API's answers name it (REQ-28 AC6). */
export type Category = LotOut['category']

type Missing<List extends readonly Category[]> = Exclude<Category, List[number]>

/**
 * The list as it is, when it holds every category the API answers with, and nothing
 * else. Any other list fails the type check.
 */
export function everyCategory<const List extends readonly Category[]>(
  list: List & ([Missing<List>] extends [never] ? unknown : { missing: Missing<List> }),
): List {
  return list
}

/**
 * The one list, in the order of the category row and the Sell form, which both read it. No
 * component keeps a list of its own (rule 24 of rules/nextjs.md).
 */
export const categories = everyCategory(['Watches', 'Cameras', 'Design', 'Fashion', 'Cars', 'Music', 'Other'])

/** Each category's icon on its chip, drawn in docs/mockup.html. */
export const categoryIcons = {
  Watches: 'watch',
  Cameras: 'camera',
  Design: 'chair',
  Fashion: 'shirt',
  Cars: 'car',
  Music: 'note',
  Other: 'more',
} as const satisfies Record<Category, IconName>
