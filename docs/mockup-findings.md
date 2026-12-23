# Mockup findings

Rendered again 2026-12-23, after the phase 2 `prd` runs (rounds 3 and 4), in headless Chromium at 1280 and 390 wide without script, again with script, and at 768 for the column count, each in light and dark. All 115 sections were captured in `.pod/screenshots/prd/`. Viewed: the restyled browse page at both widths beside `idea/phase-2/screens/s-browse-1280.png`, the new `b-notices`, `b-notices-empty`, `b-banner-one` and the redrawn `b-filter-error`, the changed lot, refusal, verify, result and zoom screens, and after round 4 `b-outbid`, `b-mybids`, `v-unsold-result` and the admin bell. Category for each: visual.

## Findings

- `b-lot`, `b-leading` and `b-outbid`, 390: the main action, **Review bid**, now ends 1,121, 1,186 and 1,270 pixels below the top of the screen, past an 844-pixel phone screen, because the new bid history sits above the bid form; before phase 2 `b-lot`'s ended at 786. Rule: at 390, a main action within thumb reach (`guides/prd.md` mockup rules; the design check below). Severity: medium. **For the founder, not for `prd`:** REQ-24 AC1 and AC4 (the founder's M-23e and M-58) ask for four rows of history before the bid form at every width, so the mockup follows the PRD. Moving the history or showing fewer rows on phones would need the founder's word (`prd-check` 2026-12-23 23:45Z agrees).

## Design checks

- Cards or tiles with no job: not found.
- Oversized headings: not found. The banner title keeps the founder's size, as in `idea/phase-2/mockup.html`.
- Decorative gradients: not found. The banner's fade keeps its text readable, as the founder's picture draws it.
- One layout on every screen: not found.
- At 390, a main action beyond thumb reach or squeezed desktop navigation: found in `b-lot`, `b-leading` and `b-outbid` (above). The phone header folds the navigation into a menu and keeps search and the bell.

Also measured, with no finding: sideways scrolling (none at any width; the chip row scrolls on its own, as drawn), links to missing sections (none; the opening list links all 115), requests to other sites (none, with or without script), script errors (none; the mockup has no role switch), text contrast in light and dark (none under 4.5:1, or 3:1 for large text; text over the banner picture was not measured), touch targets (the search field and sort menu sit inside 44-pixel pill labels), clipped text (only visually hidden labels), and 4, 3 and 2 columns at 1280, 768 and 390.
