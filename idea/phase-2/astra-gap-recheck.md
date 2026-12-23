Ready as an answer key: no, 51 open

I checked all 125 rulings. Related rulings are grouped below. I accept the founder’s rationale for dropping 1–3 and moving 4 to a decision.

I use the previous review’s abbreviations. C, R, E and H mean `coverage.md`, `prd.md`, `tech-spec.md` and `mockup.html`. P, T, M and J mean the original files under `idea/`. KP and KS mean `docs/prd.md` and `docs/spec.md`. `a/` and `w/` mean `api/app/` and `web/components/`.

### Open items

1. **7, 9.** C:244 calls journeys covered despite broken steps at C:249–256,266. BUG-44:8–10 concerns another signed-in account, not ordinary same-browser confirmation as C:250 implies.
2. **13–15, 55.** C:309,654 still cover defective validation, uploads and changed CSRF scope. C:312 locks all editing instead of three fields (KP:609). C:605 omits T:186’s edit boundary.
3. **18, 22.** C:321 cites suggestion instead of minimum (`a/auctions/price.py:45–63`). C:807 misses the first-bid exception. R:227’s $995 increment is $10, not $5 (`increments.py:10–12`).
4. **23, 25.** C:259 contradicts C:811. C:205,626,658 still cover restart recovery despite BUG-11:9–11. R:277 provides no measurable recovery bound.
5. **28, A8.** E:207 handles receipt before outbid only. A delayed leading receipt arriving after the outbid update still loses the transition (`w/live-provider/live-provider.tsx:139–150`).
6. **29, A9.** E:208 inserts a row without dispatching it. The minute sweep can skip it after closing (`a/notify/due.py:27–34,69–80`). R:229 also overlooks late-bid extensions.
7. **30, A10.** Rejection fails. A crash between claim commit and Postmark produces zero sends (`a/notify/sending.py:45–48`). T:213’s alert cannot establish P:169’s once-only guarantee.
8. **32, A7.** STR-45:12,19 excludes late payment. KS:429 explicitly accepts payment completed after deadline. C:480 must separate that agreed exception and resolve the conflicting test.
9. **33, A17.** C:271 buries existing order bugs under planned payment. “Admins can see it” still implies order access (`w/order/order.tsx:61–62`), contrary to KP:469,473,616.
10. **35.** C:378 calls privacy planned although STR-48:8–11 publishes unchecked text. D-22 recommends correcting this but R:252 excludes that story from corrections.
11. **36, A6.** E:218 clears nonnullable `rater_id`, omits surviving seller and rated-user links, and supplies no migration (`a/db/models.py:135,347–348`, E:224–229).
12. **37, 60.** C:203,375 still cover verification and complete logging despite C:381–382,682. C:406 combines built and planned mechanisms.
13. **38, A2.** Restart delays cannot justify accepting an early close. E:209 also omits the expressly approved $1 million limit (P:147–150, KP:118–122).
14. **39, 40.** R:239 still omits marking live receipts (STR-36:8–9). E:210 assumes per-entry verdicts exist. `web/lib/verify/checks.ts:15–25,168–172` returns aggregates and aborts on failure.
15. **41, 53.** R:240 lacks downloaded-file comparison and mismatch interpretation. E:217 assigns after-commit dispatch to a function whose caller commits (`a/auctions/closing.py:20–25,106–108`).
16. **42.** C:435,459 misclassify founder-operated targets as agreed departures. KP:598–600 retains both requirements.
17. **43, A18.** R:276 leaves the continually extending final minute undefined, sets no accepted workload minimum and excludes refusal latency (P:147,252,266,272).
18. **44, 45.** R:276 ignores approved public draft-photo URLs (KP:78–82,382) and cancelled-log verification. Existing checks reject cancellations (`a/log/checks.py:140–146`).
19. **46.** Optional email masking still permits names and other personal text (R:232, E:211, T:222).
20. **48.** Rejection fails. T:72 specifies Celery with Redis upon maintenance failure. KS:85’s alternatives omit that commitment. C:556 should record the engineering departure.
21. **49.** C:573–574 still covers nightly backups and omits Checkout’s edge (T:117–118). C:615,618 labels existing tables planned (`a/db/models.py:324–333,446–454`).
22. **51.** C:680 drops T:254’s single-function restriction. `a/routers/bids.py:41–47` performs additional work. R:278 omits this departure.
23. **56.** A second backup creates another run and potentially another object (`a/ops/backup.py:37–54`). C:102,684 weakens T:258 to merely having a backup.
24. **58, 59.** C:580,688 omit KS:425’s downgrade exception. C:443,666 attribute fail-on-any-vulnerability to P:251 and T:235. Only T:280 says that.
25. **61–63.** C:707–710,735–738 miscite `bin/rules.py:24–26,52–54,75–78`. Suppressions are checked, and BUG-6:8–10 omits backend and fetch defects. C:719,726 still overclaim compliance.
26. **64.** BUG-131:8–10 does not cover C:723’s named files. C:871 conflates duplicated client calculations with server authority.
27. **67.** C:778 calls one closed auction covered while citing two. C:844 still calls demo-only local verification planned.
28. **69, 71, A20.** R:183–184 omits original navigation spacing and Sell placement decision. C:924 accepts any two-line title. M:63 specifies 1440 only. No 1200 reference composition.
29. **74, 75.** E:70–71,247 omits missing-auction and session/CSRF refusals, records arrival instead of refusal time, and overlooks `support_email` being discarded (`web/lib/api/client.ts:29–30`).
30. **76.** H:425 still draws only three refusal variants. Porsche refusals link to the Rolex report.
31. **77, 88.** Unmarked proposals remain for visible support-address copying, unread semantics, 24-item nonbrowse pages, four-bid history and verification-list fields/order (R:71,102–103,117–119,126–127,137).
32. **78, 80, A14.** E:87–90 lacks browser/standalone interoperability tests for option A. Database counts miss external publication surviving a crash before local recording (STR-37:16).
33. **81, A21.** E:101’s shared event sequence cannot reproduce J:12’s bid ordinal. R:262 omits that independent choice.
34. **83.** H:425 `s-check-failed` links to an unmarked log. `bin/tamper:3–5` supplies no wrong-code mode.
35. **84, 85, A15.** E:250 tests 130 watches only. My bids initializes count to zero (`w/my-bids/my-bids.tsx:91`). The actual subscription combines displayed and own lots (`a/live/viewers.py:101–104`).
36. **89, 90.** E:116–117 uses `unpaid` instead of `order_unpaid` (`a/accounts/email_settings.py:14`). A highest-ID acknowledgment consumes unseen older rows, including delayed commits and overflow.
37. **91.** H:425 notices all target `s-lot`. A losing tie generates no outbid email event (`a/auctions/bidding.py:136–152`).
38. **93.** H:240–242,425 constrains only the desktop lot example. No-bids and no-answer exist only at 390. Single-banner exists only at 1280.
39. **94–96.** E:59,130–132 misplaces `Sort`, omits status filtering (`a/listings/browse.py:21–24,56–81`) and passes a number where `LotOut` is required (`w/verify-result/verify-result.tsx:26–44`). H:425’s lamp opens Technics.
40. **97, 98.** H:425 lacks an extended receipt and splits watched/error banner states across widths. C:144 cites nonexistent AC11. E:256 tests 90 characters against an 80-character limit (`a/schemas/listings.py:25`).
41. **99.** E:158,227 breaks old reads and filters and lacks Fashion’s reverse mapping. H:425 omits Other from chips while retaining old categories elsewhere.
42. **100.** Phone focus already works (`w/search-box/search-box.tsx:32–39`). E:27 changes a global button token despite R:195’s single-button scope.
43. **101, A12.** E:171–182 checks success statuses only and lacks previous-client behavior tests. E:64 overlooks incompatible fingerprints (`web/lib/verify/checks.ts:112–125`) and categories.
44. **102, A13.** R:209 invents a no-difference exemption. `release:65–74,89–96` still merges and tags. E:190–195 lacks storage-completion verification.
45. **103.** E:199 retains raw User-Agent reporting despite R:216. Neither account function receives the request (`a/accounts/sign_in.py:19`, `sign_up.py:19–21`).
46. **NEW.** C:23 and R:20 miscount unfiled bugs. Fifteen rows mention unfiled defects, twelve lack BUG references, three mix both (C:338,351,810).
47. **NEW.** C:508,554 cite wrong KS lines. Use KS:11,395. The procedural drop remains reasonable. C:661 contradicts C:23’s universal destination claim.
48. **NEW.** C:566,569 bury agreed bucket and hosting departures under covered (T:84,88, KS:393).
49. **NEW.** C:792,802,863 overlook BUG-98:9, BUG-146:9 and BUG-91:9/145:9. C:820 misclassifies the working tie rule over defective wording.
50. **NEW.** H:445–457’s opening fingerprint under E:77 starts `25cc14c0f4d4`, not `5d0e`. The following previous fingerprint consequently fails too.
51. **NEW.** H:416,425 shows impossible seed timings. Technics bid nine should be 6:17 PM, with bids three hours apart (`a/seed/closed.py:127–141`). Porsche bids likewise contradict `a/seed/bids.py:58–64`.

**Rulings accepted: 44. Rulings disputed: 81.**

### Screenshots and limits

I checked all 52 PNG dimensions and sampled browse, lot, notices, banner, refusal, verification, closed, My bids and Sell captures. They generally reproduce the HTML, including the missing states and inconsistent facts above. The desktop lot visibly clips at its intended scroll boundary.

I did not run the app, tests, browser interactions or deployment. I could not verify external publication, production data, delivery, uptime or unavailable original previews. Both folders remained unchanged.