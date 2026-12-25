# STR-69: The header as the founder drew it
Requirements: REQ-29, REQ-14
Visible: yes
Product: yes
Files: web/components/site-header/**, web/components/search-box/**, web/components/site-menu/**, web/components/admin-header/**, web/components/icon/**, web/lib/features/**, web/tests/features.test.ts, web/styles/tokens.css, web/e2e/frame.spec.ts, web/e2e/header.spec.ts
## What
- The [header](../docs/mockup.html#b-browse)'s logo is a red slanted "L" mark and "Lotline", large and bold, about 28 pixels at 1,200, at every width. The link's name stays "Lotline".
- The first navigation item reads "Auctions", **Sell** stays for signed-in users, and **Verify a bid** has a shield icon in the header and the [menu](../docs/mockup.html#b-menu). The current page's red underline sits on the header's bottom rule.
- The search field shows a "/" hint, hidden from screen readers. Pressing "/" outside a text field puts the cursor in search.
- From 961 pixels search fills the space between the navigation and the icons, up to 360 pixels. At 740 and below the search icon opens the field with the cursor in it.
- The account button shows a down arrow after the initials.
## Out of scope
The bell (STR-70). Turning the "/" shortcut off, which is BUG-198.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| 1,200 pixels wide | works | Mark and "Lotline" at about 28 pixels; "Auctions" first; search up to 360 pixels wide |
| 390 pixels wide | edge | The mark and "Lotline" still show; the search icon opens the field with the cursor in it |
| A screen reader on the logo and the search hint | edge | "Lotline"; the hint is not announced |
| On a page in the navigation | works | Its red underline sits on the header's bottom rule |
| **Verify a bid** in the header and the menu | works | The shield before its name |
| A signed-in user and a visitor | edge | **Sell** for the first only |
| Press "/" on the page | works | The cursor goes to search |
| Press "/" in a text field, or with Ctrl, Cmd or Alt held | edge | Nothing moves; the field gets its "/" |
| The account button | works | Initials and a down arrow, and a 44-pixel target |
| An admin page | edge | The same logo |
| Dark setting | edge | Every new colour from `styles/tokens.css` |
## Notes
Needs STR-2, STR-19 and STR-36.
The "/" key is one listener on the document (REQ-29 AC6). The shortcut cannot be turned off, a known WCAG 2.1.4 departure the founder accepted.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.
