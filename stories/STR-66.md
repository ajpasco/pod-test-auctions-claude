# STR-66: The featured banner as the founder drew it
Requirements: REQ-27, REQ-14, REQ-6
Visible: yes
Product: yes
Files: web/components/featured-banner/**, web/components/watch-heart/**, web/components/icon/**, web/styles/tokens.css, web/e2e/featured.spec.ts
## What
- From 671 pixels up, the photo fills the [banner](../docs/mockup.html#b-browse). Its left side darkens under the copy, and the subject stays clear on the right.
- Above the title, "FEATURED AUCTION" in small capitals after a red dot. The current bid and time left are about 22 pixels at 1,200, with a thin line between them.
- Three dots, centred near the bottom, show which auction is showing; the current one is longer. Screen readers hear "1 of 3".
- The heart is an outlined circle on the photo that fills red when watched. The previous and next buttons are translucent dark circles with a fine light outline, at the lower right.
- At 1,200 pixels the banner is at least about 350 pixels tall. A long title or the error message makes it taller.
- At 670 pixels and below the photo sits above the copy on dark, with the label and the dots. With [one featured auction](../docs/mockup.html#b-banner-one) there are no dots or buttons.
## Out of scope
Which auctions are featured. White text on **View auction**, which keeps dark text (D-12).
## Test matrix
| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| 1,200 by 750 pixels | works | The photo fills the banner, about 350 pixels tall, and the top of the first row of cards shows |
| The label, figures and dots | works | "FEATURED AUCTION" after a red dot; 22-pixel figures with a line between; three dots, the current one longer |
| A screen reader on the dots | works | "1 of 3" |
| Watch from the banner | works | The circle fills red, and the card and lot agree |
| Next and previous | works | The next auction, and the longer dot moves |
| An 80-character title | edge | It wraps and the banner grows; nothing is cut off |
| The banner fails to load | fails properly | Its message shows whole |
| Two featured auctions; one | edge | Two dots; no dots and no buttons |
| 670 pixels and below | edge | Photo above the copy on dark, with the label and centred dots |
| Dark setting | edge | Every new colour from `styles/tokens.css`, and text at least 4.5:1, including dark text on **View auction** |
| The photo's `sizes` | edge | The browser takes the 1,600-pixel copy at 1,200 pixels |
## Notes
Needs STR-20 and STR-38.
Every new colour, size, radius and shadow is a variable in `styles/tokens.css` with a light and a dark value (rule 13 of `rules/nextjs.md`).
Open bugs this story fixes: BUG-113, BUG-114, BUG-115 and BUG-169. The founder (2026-12-24): a story fixes the open bugs about the code or screen it changes. Fix each as its file in `stories/` says, with a test that fails first, and name each in the report. If one needs a file outside Files:, or more than about 3 USD of work, or puts this story's review at risk, leave it open and say why in the report.
