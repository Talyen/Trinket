---
type: execution-plan
status: active
created: 2026-12-24
updated: 2026-12-25
expires: 2027-01-20
---

# Trinket store conversion tests

**December 25, 8:53 pm Pacific.** 1.2.3 (22) is live. Apple accepted
1.2.4 (24) into the queue with automatic release after approval.
It and the original nine pages are Waiting for Review. The nine retained
their place. We withdrew the newer six caption pages to prioritize the app.
At the next requested check, submit the verified six-page draft
`39802970-deca-463c-8451-40d1a9766857` when either slot opens.
Keep S1 and V1 on hold until approved
and checked against [creative review](LaunchAds.md#creative-review).
Preserve the four scheduled Dec 26–27 trailer arms.

## Localized storefronts

Dec 25 readback. Versions 1.2.1 and 1.2.3 had nine localized listings,
but only en-US supplied screenshots (10 per device). Both used Fantasy
Card Battles and the older 86-character US field. Compare discovery by locale after release
against the same weekdays, separating search, browse and paid traffic.
Keep custom page tests independent.

**1.2.4 draft verified, Dec 25.** `~/.local/share/trinket/StoreGallery/1.2.4/`
contains the review index, JSON checksums, nine subtitle and keyword pairs,
and 80 screenshot positions (70 distinct source positions, Spanish reused).
Apple accepted the nine subtitles, keyword sets and localized notes.
All 80 new positions processed with matching checksums and order.
Twenty en-US screenshots and the Countess trailer match 1.2.3.
[Build 24](https://appstoreconnect.apple.com/apps/6811284921/testflight/ios/53cc9df2-e541-4b17-a3a2-5db516ed5e56)
is attached with automatic release selected. Local release checks and
[Linux CI](https://github.com/Talyen/Trinket/actions/runs/51896836829)
passed at `4c033f8aa`. Rechecked all 18 screenshot sets after attachment.
Rebuild from source if gameplay, screenshots or reviewed text change.

- Rebuild the private review manifest with
  `python3 Scripts/AdReview/gallery.py "$HOME/.local/share/trinket/StoreGallery/Dec25"`.
  Candidate order is Fox, combat, Rogue, Ranger, Wolf. The store uses
  the same Spanish game strings in Spain and Mexico. The shop was excluded
  because of baked-in English signage and variable item cropping. Preserve
  the approved English gallery. Capture on the release candidate and compare
  full-size files before submission. Never use loading frames or resize
  across device families.
- [Apple search guidance](https://developer.apple.com/app-store/search/)
  allows 100 characters per keyword field. Count commas, avoid repetition,
  trademarks and unsupported genres. Lead with offline turn-based role
  playing. Keep cards as a secondary term. No claims of keyword volume.
- Dec 25 Apple Search API software samples, limit 50 per query. US Trinket!
  first, fantasy card battles 28/43, absent for offline turn based rpg
  (47 results) and turn based strategy rpg (46). Germany rundenbasiertes
  rollenspiel 15/42, absent for offline rpg. No match for the other 12
  probes across ES, MX, BR, FR, JP, KR and TW. Preserve the German phrase.
  The private query log is alongside the gallery. These samples do not
  establish on-device rank. Repeat the same queries after indexing.
- Dec 21–24 UTC standard iPhone and iPad search, latest Apple revisions.
  US 3,165 impressions / 207 product page views / 22 reported first
  downloads / four unlock units. BR 131 / 11 / 2, DE 60 / 10 / 1, ES
  27 / 6 / 1, FR 24 / 2 / 1. MX four impressions with no download row.
  [Search includes ads](https://developer.apple.com/help/app-store-connect-analytics/acquisition/acquisition/).
  Compare equal seven-day windows by market before and after publication,
  tracking spend and placement changes. Log impressions and first downloads
  separately. Bundled changes cannot isolate individual keyword effects.

## Trailer comparisons

Dec 25 Pacific. Cleared the temporary V2/V3 hold before spend. The approved
pages share ten complete game screens on phone and tablet. Native scrolling
content is visible in context. Do not isolate cropped portraits as ad art.
Opened all four page IDs in the physical US iPhone App Store without paid
tokens. Each played a trailer first. Short and Feature diverge after their
shared Staff opening. This verifies destinations separately from paid clicks.
Google confirmed four campaigns enabled and Pending, all video copies
paused. Check delivery when the scheduled split opens.

Separate G5 hold supersedes the earlier schedule. Paused both campaigns
at $0 and verified in the experiment and account tables after reload
despite a partial bulk warning. Experiment sync was on. The 50/50
Dec 29–Jan 4 configuration showed $5/day each and $10/day combined.
Google rejected $0.85/day. The control had one 20s video, the treatment
had 20s and 16s videos. Both used trinket-g5-pair. Do not restart this
as a head-to-head test. Rebuild with one distinct asset and tag per arm,
matched settings and $12.50 total per arm if Shorts merits another test.

On December 24 Pacific, Google showed **Scheduled** for
`Trinket CPP V2 and V3 | iPhone trailers | Dec 26-27`. The four Demand Gen
campaigns showed Enabled and Pending, December 26–27, 2026. Each receives
25% of experiment traffic and has a $12.50 lifetime budget. Read the results
as two $25 comparisons. Do not rank across pairs or count this as a test
against screenshots.

| Campaign prefix | iPhone preview | Saved token |
| --- | --- | --- |
| Trinket V2 A Short | Short Trailer | tr-v2-short |
| Trinket V2 B Feature | Feature Reel | tr-v2-feature |
| Trinket V3 A Countess | Blood Countess | tr-v3-countess |
| Trinket V3 B Treant | Blight Treant | tr-v3-treant |

Copied G6, Ad group 1, with the same audience, inventory, bids, branding,
copy and enhancements. Removed tablets from the iOS 18+ template before
copying it. Checked that only Illustrated logo was enabled in each arm,
the video ad was paused and all four saved direct App Store URLs matched
their intended pages. Google flagged no detected difference and pending ad
reviews. Only the destination varies for the viewer. Average CPC is Google's
diagnostic. Rank with the Apple outcomes below.

December 24 afternoon recheck. Google listed campaign pending for each
image ad. The blank Demand Gen form first accepts Dec 25. The saved split
shows duration and Cancel, with no start-date edit. Its campaigns are
absent from the new split selector. Retained the Dec 26 flight. Advancing
only the campaigns risks unsplit spend. No duplicate or new budget.
For future approved tests use the earliest common selectable date.

The web preflight separately verified HTTP 200, page IDs and campaign
and provider tokens after redirect. Apple removed `mt`.

- [ ] On Dec 26 verify all four image approvals, matching starts, device
  delivery and spend split. Hold the affected pair if delivery is unmatched.
- [ ] Close on Dec 27 Pacific. Include the Dec 28 UTC spillover and label
  partial dates. Do not apportion Pacific spend to UTC days without hourly
  exports. Check Apple revisions and [cohorts](PurchaseFunnel.md) separately.
- [ ] Compare Wizard and Frost Whelp against a supported finalist next.
  If no winner emerges, use Short Trailer as a predeclared benchmark.
  Keep the existing default-page preview test independent.

## First round

| Test | Arm A | Arm B | Single change | Status |
| --- | --- | --- | --- | --- |
| S1 | Fox, Rogue, combat | Rogue, Fox, combat | Swap screenshots 1 and 2 | Waiting for both approvals |
| V1 | Control, original screenshot order | Short Trailer, same screenshot order | Add one iPhone preview | Short Trailer approved, waiting for Control |

Start together. Prefer one [Google Demand Gen custom experiment](https://support.google.com/google-ads/answer/13719071?hl=en)
with four equal randomized groups to avoid audience overlap. Otherwise use
two simultaneous 50/50 randomized splits with disjoint groups. Compare only
within each pair. Ordinary ad rotation cannot isolate the destination.

| Arm | Google label | App Store Connect page suffix | Campaign token | USD lifetime |
| --- | --- | --- | --- | ---: |
| S1 A | Trinket S1 A Fox | Store Lab / Fox | tr-s-fox | 12.50 |
| S1 B | Trinket S1 B Rogue | Store Lab / Rogue | tr-s-rogue | 12.50 |
| V1 A | Trinket V1 A Control | Store Lab / Control | tr-s-control | 12.50 |
| V1 B | Trinket V1 B Short | Apple Ads / Short Trailer | tr-v-short-trailer | 12.50 |

The owner approved up to $25 per comparison. This round puts $50 total
across two tests. Use fixed campaign totals and two full Pacific days with
the same start and end. If minimums, review delays or format restrictions
prevent a matched launch, hold and record the issue. Never use uncapped
daily budgets or raise an existing campaign to fund these tests.

### Launch checklist

1. Check [custom pages](https://appstoreconnect.apple.com/apps/6811284921/distribution/productpages).
   From `~/.local/share/trinket/launch-reporting/2026-12-23/StoreTests/`
   run `node preflight.mjs`. It checks live approval, visibility, version,
   locale, promo, screenshot order and checksums, and completed previews
   against the verified submission. Use the full links in `Test-links.csv`.
   Its status column is a submission snapshot. Verify each native handoff
   with the intended page, provider and token before sending paid traffic.
2. Search for the four labels and existing experiments before creating
   anything. Apply the [native destination rule](LaunchAds.md#native-store-destinations)
   to every arm. If a native route exists but loses the page or token,
   hold the comparison. Never add a web control. Where only direct store
   links are available, use fresh paused copies of G6, Ad group 1, **Illustrated logo**
   image ad only. It had 242 clicks on 8,848 impressions for $19.51 at
   setup. These historical clicks are excluded from the experiment.
   Preserve the same assets, copy, CTA and branding. Exclude G6's video
   from every arm. Restrict all four equally to US English iPhone traffic
   on iOS 18+ where supported. Never pool iPad traffic into the trailer test.
3. Compare all four saved settings before enabling. Match audience, exclusions,
   device, geography, language, inventory, optimization, enhancements, bid
   strategy, dates, rotation and spend. Only labels, page and tracking may
   differ. Verify final URLs after any automatic synchronization. Keep G1/G4,
   G2/G3, G5, G6 and G7 separate. Leave the [default-page test](LaunchMarketing.md#store-experiments)
   untouched. If a platform cannot preserve the split, do not call it randomized.
4. Record launch time, actual allocation, review state and first delivery
   per arm. Check spend and parity after launch. If delivery is staggered
   or a destination falls back, flag the affected interval and rerun a clean
   comparison before selecting a winner.

## Results

Use matching UTC windows. Replace pending fields with observed values at
first delivery, close, and days 7, 14 and 30 after the last included download.
Keep raw exports, campaign IDs, account details and receipts private.
Dashes mean no observation yet. Mark Apple suppression as unknown.

| Arm | Window UTC | Spend USD | Impressions | Clicks | Unique page visitors | First downloads | Unlocks | Net USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V2 A | Pending | 0 | 0 | 0 | - | - | - | - |
| V2 B | Pending | 0 | 0 | 0 | - | - | - | - |
| V3 A | Pending | 0 | 0 | 0 | - | - | - | - |
| V3 B | Pending | 0 | 0 | 0 | - | - | - | - |
| S1 A | Unlaunched | 0 | 0 | 0 | - | - | - | - |
| S1 B | Unlaunched | 0 | 0 | 0 | - | - | - | - |
| V1 A | Unlaunched | 0 | 0 | 0 | - | - | - | - |
| V1 B | Unlaunched | 0 | 0 | 0 | - | - | - | - |

Use first downloads per unique page visitor when both measures cover the
same audience. Also report first downloads per destination click and gross
spend per first download. Reconcile page and token counts without adding
them. Flag missing attribution, repeated visits and non-test traffic. Compare
uncertainty and sample size before naming a winner. Google click-through
rate measures the ad before the visitor sees the page. Apply the
[efficiency review](LaunchAds.md#repeat-or-stop) before scaling.

**Separate baseline.** On December 23 the existing randomized preview test
showed 485 unique impressions and 1.28% conversion with video versus 465
and 2.26% without. Apple showed 0% confidence. It includes preorders and
cannot be used as an arm in these paid comparisons.

December 24 Safari check of the default test showed 613 original impressions
at 0.97% and 606 screenshots-only at 2.61%. Apple showed 1.3% confidence.
Keep collecting. No winner or individual trailer conclusion yet.

### December 24 Apple reconciliation

Dec 25 morning refresh. Sales and Trends Pacific had 23 first units
worldwide, 19 US (18 iPhone, one iPad), no paid unlock rows. Excluded
two updates and one redownload. Standard UTC Analytics showed two US
iPhone purchases on Dec 24. One belonged to a preorder, leaving one
non-preorder purchase ($3.50 proceeds) from an app-referral store sheet.
Keep calendars and cohorts separate. Never add these counts.

US iPhone first downloads from app-referral sheets rose from five on
Dec 23 to 11 on Dec 24 UTC. One additional iPad makes 12 across devices.
No Dec 24 engagement denominator or detailed campaign breakdown yet.
Do not assign the increase to T5 or Reddit. Recheck matched UTC days.

Google Experiments confirmed V2/V3 Scheduled Dec 26–27 with all four
campaigns at 25% each. Per-ad approval unverified. G5 separately
scheduled Dec 29–Jan 4. App and nine pages still waiting. Six-page
draft still ready for the next slot.

### US referral baseline before the split

December 22–23 UTC, refreshed December 24. Standard engagement
and download reports (14 and 3) show the following for app referrals only.

| Apple surface | Page views | First downloads excluding preorders |
| --- | ---: | ---: |
| Dec 22 product page | 795 | 1 |
| Dec 22 store sheet | 69 | 4 |
| Dec 23 product page | 632 | 1 |
| Dec 23 store sheet | 147 | 6 |

The afternoon refresh supersedes the earlier Dec 22 counts of 761 and 67.
Restricting the same standard reports to iPhone gives 1,425 product page
views and two first downloads over both days, versus 210 sheet views and
nine first downloads. These are separate event counts. Repeats, differences
in acquisition mix and reporting delays preclude a user conversion rate
or causal comparison. Detailed iPhone rows include 877 TikTok and 285
YouTube product page views and 44 Reddit sheet views. No matching first
downloads by campaign were visible. Prioritize checking the handoff and
listing with [aligned exports](../../Attribution/README.md#click-to-first-download).

Dec 23 detailed US tagged views included 295 TikTok product views, 185
YouTube product views (105 G6) and 26 Reddit sheet views. TikTok also
had 40 untagged sheet views under its main bundle ID. Standard US app
referral sheets showed two paid unlocks and $7 proceeds across all apps.
No per-campaign purchase or download counts were available. See the [routing audit](LaunchAds.md#native-store-destinations). These aggregates alone cannot identify a winner.

Dec 22 detailed engagement (15) includes 551 TikTok and 99 YouTube product page
views on the default page. The G6 recommendation token accounts for 63
of the YouTube views. TikTok also had 22 store sheet views. Detailed
downloads (4) returned no matching US first-download rows. Channel
conversion is unknown. Count both surfaces separately when diagnosing
handoffs. Views can repeat and downloads can lag. Never divide across
reports to claim a visitor conversion rate or add detailed and standard
counts. These figures predate S1 and V1.

TikTok's December 22 UTC product page rows split into Broad Wizard 181,
Broad Countess 127, Tabletop Treant 133, Countess 71 and Wizard 39.
The 22 sheet views lacked campaign tokens. TikTok reported zero
[landing page views](https://ads.tiktok.com/resources/help/article/landing-page-view)
for 1,686 destination clicks through December 23 Pacific. This web metric
misses observed native arrivals. Avoid optimizing these links for it.

For each refresh, run `python3 tiktok_funnel.py` beside the private December
24 reports after refreshing the inputs. Use the latest revision per event
date. Compare Apple UTC days to TikTok hourly exports starting 16:00 Pacific
the previous day in December. Record missing dates and suppressed rows as
unknown. Check native iPhone routing separately from web redirects. If
arrivals persist with weak downloads, compare a matching gameplay opener
against Control while keeping the ad fixed. Do not mix with S1 or V1.

## Full-bleed captions

On December 24 UTC a review slot opened. The six-hour check verified all
six US caption pages and submitted them together. Apple returned **Waiting
for Review** on submission and readback. That submission was later withdrawn for the app. Keep the retry disabled. Keep these
pages and the three framed Copy pages out of paid traffic.

| Pair | First three shots | Page suffixes |
| --- | --- | --- |
| C1 | Fox, Rogue, combat | Fox Tactics / Fox Offer |
| C2 | Rogue, Fox, combat | Rogue Tactics / Rogue Offer |
| C3 | Combat, Rogue, Fox | Combat Tactics / Combat Offer |

Each pair changes only the first three captions. Use full-bleed shots with
gold trim above single-line captions and a dark fade clear of faces.
Tactics uses “Pick a Companion”, “Pick your hero” and “Turn-based battles”. Offer highlights no
subscriptions, offline play without ads and trying three chapters. Keep
access restrictions out of captions. Shared promotional text explains the
free chapters and one-time unlock. It differs from S1, so a plain comparison
needs a new control with matching text.

Verified all 120 iPhone and iPad positions, including checksums for 36
overlays. No previews. Recheck with `node verify.mjs` and use the separate
`Test-links.csv` in that directory. No traffic or spend yet. Prioritize the
best-supported order from S1 and the combat comparison. Use the same split,
budget cap and reporting rules as S1 for each pair.

## Next comparisons

After the preview test, compare the US English default order with a
Ranger and Wolf sequence. Both are free starters. The current second
image shows Fox, a paid choice. The next test asks if showing a playable
pair in battle and then their abilities improves conversion. Use the
existing ten positions in order 6,3,10,1,2,4,5,7,8,9 on iPhone and
1,3,10,6,2,4,5,7,8,9 on iPad. Recheck images against the approved store
before setup. Keep preview state, text and icon equal and leave other
locales alone. This tests the sequence as a whole. Compare purchase
quality separately, since Apple does not assign our sales to these arms.

- Compare the stronger S1 order against Combat (combat, Rogue, Fox).
  Wolf with Ranger and Blood Countess first are separate
  lineup tests.
- Test Feature Reel, Wizard and Frost Whelp, Blood Countess and Blight
  Treant separately against a concurrent screenshot control. All five
  preview pages share Control's screenshots and promotional text. Videos
  are iPhone only. Use fresh attribution tokens for each new comparison.
- Validate finalists with the next native randomized store experiment.
  Keep inconclusive outcomes open. Further comparisons are queued, not live.
- Keep [A11](LaunchAds.md#a11-us-search-results) separate from these comparisons.
