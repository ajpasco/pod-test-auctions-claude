# STR-11: Describe an item and preview it
Requirements: REQ-2
Visible: yes
Product: yes
Files: api/app/routers/listing_drafts.py, api/app/listings/drafts.py, api/app/listings/rules.py, api/tests/listings/test_drafts.py, web/app/(sell)/sell/**, web/components/listing-form/**, web/components/listing-preview/**, web/lib/api/listing-drafts.ts, api/app/listings/errors.py, web/e2e/sell-form.spec.ts
## What
- Below the photos, the seller fills in title, description, category, location, starting price, length and start on [Sell an item](../docs/mockup.html#s-sell).
- Start is **Now** or **At a set time** within the next 7 days, in the seller's own time zone.
- Each empty or wrong field shows its message from the PRD's table, as in [field errors](../docs/mockup.html#s-errors).
- **Preview** shows the [lot as others will see it](../docs/mockup.html#s-preview). **Edit** goes back with everything kept.
- Nothing is public, and the draft is still there after a reload.
## Out of scope
**Publish** (STR-14), which stays hidden until then.
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Fill every field and preview | works | The preview shows each value and the photos |
| Preview with every field empty | fails properly | Each field's message, and no preview |
| Titles of 80 and 81, descriptions of 2,000 and 2,001, locations of 60 and 61 characters | edge | Only the first of each pair passes |
| Prices $0.99, $1, $10,000, $10,000.01, "abc" and $5.005 | edge | Only $1 and $10,000 pass |
| Start in the past, in 7 days, and in 7 days and 1 minute | edge | Only the second passes |
| Send a category or length outside the list straight to the API | fails properly | Refused with the field's message |
| Another account opens the draft, or a visitor searches for it | fails properly | Not found |
## Notes
Needs STR-10.
The Start choice stays visible when the form has errors (BUG-5). Field labels line up (BUG-4).
