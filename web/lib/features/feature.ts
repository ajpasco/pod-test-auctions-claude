/** Who is looking at the menu. Null is a visitor. */
export type Viewer = { accountId: number; isAdmin: boolean } | null

/** A feature's entry in a menu. */
export interface Feature {
  label: string
  /** An address, or one made from the signed-in person's account ID. */
  href: string | ((accountId: number) => string)
  /** The header's links, the signed-in person's own menu, or the admin pages' links. */
  place: 'main' | 'profile' | 'admin'
  /** Whom it is shown to. The API decides what each person may do. */
  audience: 'everyone' | 'signed-in' | 'admins'
  /** An icon before the label, in the header and the menu (REQ-29 AC4). */
  icon?: 'shield'
  /** Its story sets this to true. Until then it is in no menu and its page answers 404. */
  ready: boolean
}
