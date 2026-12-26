---
type: execution-plan
status: active
created: 2026-12-22
updated: 2026-12-25
expires: 2027-01-20
---

# Launch ads and attribution

## How to make decisions

Grow the audience by getting more first downloads per dollar. Find the
biggest measurable loss between ad, store and install. Fix that first.
Paid unlocks are a quality check. Breaking even is optional. When attribution
is thin, show what is known and what would change the decision.

Start here, then [creative review](#creative-review) and [repeat or stop](#repeat-or-stop).
Dated entries are evidence of past decisions. Consult only the relevant
experiment when needed. Check current delivery before acting. This document
grants no spending authority. Keep creator sponsorships on hold.

Use judgment within the owner's spend, device, privacy, rights and brand
limits. Choose experiments for their expected impact and what they can
teach us. Keep a strong control. Skip redundant variants, avoid splitting
a small budget too thinly and explain material tradeoffs. Protect matched
tests from unrelated changes. Fix an obvious defect immediately and mark
a new measurement period if the change breaks comparability.

Watch the ad as a player at normal speed and phone size. Can someone
understand the choice, see its consequence and tell what to try? Compare
any adaptation with the original in the same placement. Judge the whole composition.
Native overlays are expected. Use safe-zone guides to diagnose problems. Obscured
decisions, misleading crops and unreadable promises are reasons to change
the asset or placement. Prefer the original when an edit weakens it.

Follow the [workspace workflow](../../AGENTS.md#workspace-and-workflow) and
[verification policy](../Platform/Verification.md). The [launch calendar](LaunchMarketing.md)
owns review dates. Keep private evidence, contacts and account details out of Git.

## Paid storefront comparisons

[Store conversion tests](StoreConversion.md) owns approvals, matched ad
settings, attribution and results. Keep platform experiments separate.

## Creative review

[Dashboard source](../../Scripts/AdReview/index.html). Open the private
`~/.local/share/trinket/AdReview/index.html` on the launch Mac. No server,
sign-in, approval step or scheduled polling. On each marketing pass, save
raw Safari previews beside that local file, never in Git. Group copy-only
duplicates. Add distinct artwork, player shapes and platform overlays
to the source inventory with dated notes, actual status, original filename
and preview bounds in pixels for a 2940 × 1656 capture. Check every tile
against its placement name and saved eligibility after grid changes.
Refresh the local gallery from the repo root with
`python3 Scripts/AdReview/performance.py "$EXPORT" --period "$DATES" --reddit "$FIRST" "$SECOND" --output "$HOME/.local/share/trinket/AdReview"`.
Use reconciled.csv from Tenjin, detailed.csv from US Apple Analytics
and disjoint native Reddit CSV filenames in the export folder. Include
date ranges and zones in DATES. Keep retired previews. Check filters,
originals and zoom. The snapshot is private and static.

Optional private `decisions.csv` columns in the same folder are
`platform,experiment,action,spend,impressions,clicks,views,first,purchases,score,period,source,reason`.
Use one row per platform and experiment. Leave unknown counts empty.
Keep distinct time zones and source labels. Never sum overlapping rows.

### Dec 25, 6:55 pm Pacific

- Apple Ads December to 6:25 pm, 7,800 impressions, 50 taps, $65.06,
  one new download and zero redownloads. Paused US Search Tab ($19.46,
  11 taps, one new) and A16 US Broad ($12.75, 11 taps, zero). Recheck
  A17 Canada ($8.69, 10 taps, zero) above $10 with reporting lag.
  Four automated campaigns still had zero impressions. No bid increases.
- Verified A21 Mexico Search Results and group running. Search Match on,
  all eligible users, no copied keywords or custom ads. $0.60 max CPT,
  $3 daily average through Dec 31 00:00 Pacific. Check Spanish queries
  before adding exact terms. [Fixed end budget](https://ads.apple.com/app-store/help/bids-and-budget/0016-manage-budgets).
- TikTok T6 interim $12.28, 1,478 impressions, 17 destination clicks.
  Three Chapters $12.11/16 vs Choices $0.17/1. Asset rows refresh
  separately. Short and Treant drew 13 clicks combined. Zero SKAN
  conversions reported so far. Wait for delayed results after Dec 26
  08:25 Pacific. If installs justify a repeat, use Short in both arms
  with equal spend and the same audience. Test “Play three chapters
  free” against “One hand. Which hero gets the next move?” Avoid
  inferring a copy winner from automatic allocation.
- Linked Reddit R21, R24, R26 and R27 to Trinket in Tenjin. Seven-day
  unlinked queue empty after confirmation. Re-export before comparing
  spend. This fixes cost mapping only. Support reply still pending.
- G8 stays paused pending the [Google import check](InstallCampaigns.md#google)
  after Dec 26 afternoon. Four Google trailer arms scheduled Dec 26–27.
  Compare Apple views and first downloads by tag after reporting catches
  up. Keep Meta M1/M6 and Reddit R16/R28 comparisons at current budgets.
  1.2.3 still waiting for review. No public partner SDK changes.

### Dec 25, 5:18 pm Pacific

- Reddit accepted R28 Germany (Processing, score 93%). Dec 25 5:30 pm
  to Dec 28 1:30 pm Pacific. iOS only, lowest cost clicks, $20.83 lifetime
  plus up to 20% ($25 maximum). R16's German three-chapter offer, same
  Ranger and Fox Card and icon in Compact and Conversation. Both AI labels
  enabled. All three previews readable. Download opens the Apple link
  tagged trinket-r28-de. Auto targeting with StrategyGames, StrategyRpg
  and JRPG suggestions. Auto placements reverted to Feed when switching
  panels. Explicitly selected Feed and Conversations and verified both
  on review. Compare with R16 manual Feed during overlapping delivery.
  Timing and two delivery changes preclude isolating a single cause.
- Dec 25 through 5:11 pm. R16 $3.05 / 11 clicks ($0.28 vs $0.49–0.51
  UK, AU and CA manual Feed). MX $0.64 / 5 and BR $0.33 / 3. Too early
  to scale. R6 cumulative $20.61 / 39. Recheck Apple first downloads per
  dollar by Dec 28. Missing campaign tags remain unknown.
- Clear selected ad groups as well as campaigns before exporting Ads.
  R27 alone returned $0.33. Unfiltered export matched $65.90, 10,673
  impressions and 154 clicks for Dec 25 partial.
- Rechecked six withdrawn caption pages (Fox, Rogue, Combat with Offer
  and Tactics). All Ready for Review, 120 positions verified including
  36 caption checksums. Reviewed 12 phone and tablet compositions.
  Single lines, clear faces. Requeue when an Apple review slot opens.

### Dec 25, 5 pm Pacific

- TikTok T6 Active, $7.16 / 810 impressions / 10 destination clicks.
  No positive result displayed. Allow reporting lag. Recheck after Dec 26
  08:25 PT. No duplicate or payment. Meta M5 and M6 showed Preparing in
  the loading grid, delivery unconfirmed. No comparable install evidence.
- Reddit 93%. Web pixel advice cannot measure the App Store transaction.
  R27 Brazil $0.19 / two clicks and R26 Mexico $0.53 / four. R3 $26.70 /
  51 clicks, R4 $26.84 / 60, R6 $20.27 / 38 from Dec 1–24 plus today's
  partial. R5 paused. Check Apple arrivals and first downloads before
  replacing R6. Do not join a Brazil-only export to the account totals.
- Apple 20 campaigns, same spend since prior read on Search Tab, A16
  and A17. No post-change signal. Actual keyword recommendations panel
  now offers 141 suggestions across markets. Many unrelated titles and
  brands. No blanket application or bid increases. See
  [organic search baseline](StoreConversion.md#localized-storefronts).
- The dashboard separates daily iPhone and iPad search by territory
  from paid results. Refresh the dated decision table on review. Raw
  Apple standard TSV sets 3, 12 and 14 supply search, with latest
  revisions per date and preorders excluded. Never add it to ad reports.

### Dec 25, 4:35 pm Pacific

- Meta published M5 and M6, each $25 lifetime through Dec 28, Apple
  App Store install optimization. M5 Germany in review. German Frost
  Whelp, three chapters free then €5.99, Facebook and Instagram feeds.
  Owner authorized existing payer and advertiser disclosure for M5.
  M6 US leads with "$4.99 once. No ads or subscriptions. Play the first
  three chapters free, then decide." Matched M1's five trailers, headline,
  broad targeting and Facebook and Instagram Stories and Reels. The sixth
  record is a disabled still. Separate AI labels on the new active ads.
  Compare reported installs per dollar before clicks. Timing, disclosure
  and delivery mix can differ. This is a directional comparison.
- Google Ads showed all four V2/V3 image ads enabled with pending campaigns
  and the alternate ads paused. $12.50 per arm, Dec 26–27. Only the store
  trailer changes within each pair. Confirm actual delivery after start.
  G2 $27.33 / 353 clicks, G6 $36.04 / 501 clicks ($40 cap despite name).
  No increase. Read Apple's lagged campaign report before scaling.
- Apple US Dec 22–24 UTC, latest daily revisions. G2 had 199 product
  page views (193 from YouTube, six Browse), G6 333 (319 YouTube, 14
  Browse). Neither tag showed a store sheet row. Across ALL app referrers,
  1,987 page views and two visible first downloads, one day missing.
  Store sheets had 371 views, 22 first downloads and three purchases.
  These source totals overlap campaigns. Never assign them to individual
  ads or treat a missing row as zero. Prefer native installs and measure
  downloads. Clicks and views have different dates and counting rules.
- Organic follow-up for [Mobile Game Report](https://www.mobilegamereport.com/submit)
  using the developer pitch below and a [dedicated store link](https://apps.apple.com/us/app/trinket/id6811284921?pt=129447770&ct=trinket-mgr&mt=8).
  Submitted Dec 25. The site confirmed queue entry. No contact details. Pocket Gamer already contacted. Keep AppRaven
  referrals separate and check again after the update.

### Dec 25 afternoon, Pacific

- Meta published M4, one US iOS install ad, $25 lifetime through Dec 28.
  Broad audience. Same free chapters and US price as M1. Rogue and Fox
  still on Facebook and Instagram feeds only. Checked both previews after
  removing the extra carousel. Compare with M1 trailers directionally
  because placements differ. Check delivery and reported installs first.
- Reddit confirmed R26 Mexico and R27 Brazil, both Processing. Spanish
  and Brazilian Portuguese shared-hand question with Frost Whelp in Card
  and icon in Compact and Conversation. Reviewed all layouts and BR Card.
  Both AI labels on. Same auto settings, communities, $0.20 CPC target
  and $20.83 lifetime plus overage as R25, iOS only, 93% each. Dec 25
  3:30 and 4 pm respectively to Dec 28 1:30 pm. Check trinket-r26-mx
  and trinket-r27-br in all-territory Apple campaign reports. Missing
  rows are inconclusive. Compare first downloads per dollar, then unlocks.
- TikTok T6 at 3:33 pm, $5.20 / 599 impressions / 8 destination clicks.
  In custom reports use Targeting > Placement for actual inventory.
  All TikTok. Ad group > Placement only shows Automatic Placement.
  No duplicate or top-up. Revisit if off-network delivery emerges.
- Apple A16 month to date UTC $12.75 / 458 impressions / 11 taps /
  zero reported installs. Added exact negatives in A16 only for mobile
  legends ($1.34), oregon trail ($0.79) and ai dungeon (no spend).
  Other paid queries were hidden. Verified $0.50 max CPT for turn based
  combat, turn based rpg, casual rpg, tactical rpg and fantasy rpg.
  Three unspent terms remain $1. Daily budget unchanged at $4.15.
  Compare incremental spend and taps from this point. Search Tab still
  one install at $19.46. A17 $7.71 / nine taps / zero installs.
- AppRaven daily first downloads Dec 20–24 UTC were 7, 14, 4, 4, 0.
  Separate the launch spike from sustained referrals. Check collections
  and new version visibility before paying for promotion. No outreach.
  [AppRaven](https://apps.apple.com/us/app/id1490607195) supports
  collections and alerts. No identified source collection. A
  [MiniReview discussion](https://www.reddit.com/r/minireview/comments/1xyxn87/)
  concerns Android. Confirm iOS submission eligibility and outlet rules
  before using this private draft.

> I’m the developer of Trinket!, a turn-based RPG for iPhone and iPad.
> Your hero and companion share a hand of cards. Who attacks next,
> your hero or your dragon? Play three
> chapters free, then unlock the rest once for $4.99 in the US.
> The game uses AI-assisted illustrations.

### R25 shared hand, Dec 25 Pacific

R25 showed Active at 3:28 pm with no spend shown yet. Auto
targeting with StrategyRpg, StrategyGames and JRPG suggestions, automatic
placements, 93% editor score. Dec 25 2:30 pm to Dec 28 1:30 pm Pacific.
$20.83 lifetime plus Reddit’s 20% allowance, maximum $25. CPC cost cap
targets a $0.20 average versus the suggested $0.45–1.11. Watch for low
delivery. Do not raise the target to force impressions.

R25 A uses original wizard and frost whelp art in Card. Compact and
Conversation use the app icon. Reviewed all three and both AI labels.
“Two allies share one hand of cards. Who plays next? Try three chapters
free.” Download links directly to the US store with `trinket-r25-pair`.

Aim for about $1 per Apple first download. At 20 cents a click that takes
one download in five clicks. Divide actual spend by first downloads after
reporting settles. Compare the whole offer and bidding approach with R4 A
directionally. Multiple variables changed. No extra logo funding. If Apple
suppresses the result, inspect sheet traffic before deciding on a repeat.

### Apple campaign evidence, Dec 25 Pacific

On each requested review, open App Store Connect → Analytics → Metrics.
Select By Campaign, all territories and the same date range for Product
Page Views, First-Time Downloads and In-App Purchases. Export each as CSV
from See More into the private export folder with its original filename.
Use one set per folder. The dashboard reads these alongside the US detail.
Check the separate Campaigns summary for total downloads. Never substitute
total downloads for first downloads or add overlapping sources.

Only `trinket-r4-free` appeared for Sep 26–Dec 24 UTC. Confirmed the tag
was unique to active Reddit R4 A among 55 ad records. Apple showed 32
page views, six first downloads (one Dec 23, five Dec 24) and one in-app
purchase Dec 24. Unique devices unavailable. US detailed export showed
25 store sheet views and no download rows for this tag. Prefer the aggregate
for link outcomes. It covers more territory and has different suppression.

Reddit Dec 1–24 Pacific showed R4 A $13.02 for 33 clicks. Roughly $2.17
per Apple first download, with an eight-hour cutoff mismatch and possible
attribution lag. Keep the illustrated logo, developer voice, free start and
$4.99 price as the control. R4 has remaining lifetime budget through Dec 28.
Compare R9–12 on their distinct tags before duplicating audiences. Neither
a missing campaign nor the single purchase proves a creative winner.

Apple App Referrer, Dec 18–24 UTC across territories, showed Reddit 196
views / 16 first downloads / 2 purchases and Facebook 19 / 5 / 1. Web
Referrer reddit.com showed 45 views and six first downloads. These include
possible organic traffic and overlap campaign evidence. AppRaven showed
29 first downloads and two purchases. Check that source on the next pass.

Tenjin Nov 25–Dec 25 UTC imported $468.39 across five networks. Only
Apple Search Tab reported an install ($19.46) in that export. Paid
attribution remains incomplete. Apple Sales Dec 20–24 Pacific showed 111
US app units and 12 US unlocks across all sources. Keep separate.

December 25 Pacific, superseding the earlier launch notes. Keep native
previews private. The local Ad-Review gallery includes historical ads.
Record each ad, placement, device, creative and disposition before launch.

- Require eligible iPhone/iPad only. Verify saved OS and inventory
  settings separately from preview chrome. Check delivered device reports.
  Use existing trailers only for vertical video. No slideshows.
  Never use portrait video in a nonportrait player. Exclude incompatible
  automatic placements or supply a separate native composition.
- Review at phone size with sound off, including transitions, generated
  carousels and the destination. Inspect suspect edges at full size.
  Keep a cohesive ad when controls cover incidental detail. In the T6
  originals the button crosses cards while the party, enemy, damage
  and offer still read together. Keep Countess and Treant as framed.
  Fix missing letters in featured names, stray panels, or crops that
  obscure the subject. Recheck the affected placement after publishing.
- Reddit showed iOS for 24 groups. R1/R2 video already off. Paused all
  five R6 videos after seeing portrait footage in wide players. Verified
  inactive. Keep R6 stills. R21–24 A, R3 C and R4 C off for screenshot
  defects. Published B in each existing US iOS group at $20.83 lifetime.
  Verified Card, Compact and Conversation. All four B ads verified Active
  after processing. Tags use `trinket-r21-fox-art` through
  `trinket-r24-wizard-art` with rogue and bear in the middle.
  Verified R3 D Frost Whelp and R4 D Bear standalone art active
  on existing budgets. Tokens trinket-r3-whelp-art and trinket-r4-bear-art.
  Compare D to A/B from its own start. Check short headlines separately
  in Conversations where the thumbnail can replace the main art.
- [TikTok T6](InstallCampaigns.md#december-25-tiktok-verification)
  owns current files, copy, ad status and results. Avoid blurred uploads.
- For this TikTok placement, start from the 952 × 1920 gameplay master.
  The library accepted that size but delivery rejected it. Keep the
  entire image at 60 fps, centered with 64 px of dark game background
  per side in a 1080 × 1920 file. The narrow player crops the margins.
  Check the full T in Twin Casting, including later scenes. Local exports
  live in `AdReview/Trailers/TikTok`. Other players may show the margins.
- Meta verified all three Blight Treant stills off. Reviewed all 100
  placement samples. Price, M2 and M1 each went from 19 placements to
  Facebook and Instagram Stories and Reels only. Published individually
  and reopened each in Processing with iOS, four included and zero
  limited-spend exceptions. No budget change. Use the individual ad set
  under Placements → Show more settings. Bulk editing was misleading.
  Draft count rose from 23 to 40. Never bulk publish or discard. Treat
  results before and after this change separately. At the next readback all 15 videos
  showed Preparing and all three stills Off. Saved Meta previews predate
  the exclusions. Verify actual delivery after preparation.
- Google reviewed 24 ad rows. Use illustrated stills in wide feeds.
  Keep videos off. [Store trials](StoreConversion.md) use stills.
  Apple search images fit
  both devices. The current search examples are too similar to treat
  them as distinct creative treatments. Product Pages A17 showed
  charts without an ad preview. Do not treat it as visually verified.

## December 25 follow-up, after 10 am Pacific

Historical R5 replacement. Both C ads were subsequently retired.
Verified 49 ads and distinct destinations in View Setup. Download CTA,
AI image and thumbnail disclosures, 4:5 smart crop. No new funding.
Both use the existing US iOS Feed plus Conversations groups through Dec 28.

| Group and audience | Press image and headline | Apple campaign token |
| --- | --- | --- |
| R3 C automatic | [Frost Whelp](../../Website/press/previews/frost-whelp.jpg) · Bring a dragon. Play three chapters free. | `trinket-r3-whelp` |
| R4 C RPG communities | [Bear](../../Website/press/previews/bear.jpg) · Fight beside a bear. $4.99 unlocks the game. | `trinket-r4-bear` |

C retired. Compare D to A/B within each group after delivery starts. Media and copy
both changed. Allocation is automatic. Compare spend per tagged Apple
arrival and first download, retaining missing values as unknown. Check
each ad for delivery before adding more. Use the >$10 early stop only
for clear underperformance against a comparable control.

- Meta owner reported individual verification in progress. Await review.
  Leave Price and M1/M2 running. Preserve the offer comparison.
- Google G7 replacement coverage comes from the four scheduled V2/V3
  ads based on G6. Preserve those matched comparisons. For G8 see the
  [Google event check](InstallCampaigns.md#google-event-check).
- TikTok T6 active. Check
  effective time left before Dec 26 at 08:25 Pacific. No extra funding.
- Apple last seven completed days. All four Automated groups Running
  with Search Match On, $0 and zero impressions. CA, AU and UK also
  have running exact groups. Apple recommends [two weeks before CPA changes](https://ads.apple.com/app-store/help/campaigns/0095-maximize-conversions).
  The original week is shorter. Preserve end dates. Auction competitiveness
  remains a hypothesis. No evidence of a disabled group or exhausted budget.
  Of 141 unique keyword and country suggestions only three were at or below
  $1, none a strong fit. UK strategy games $14 and CA strategy game $19
  exceed our limits. Keep A16 broad, A15 Search Match and A17 similar
  categories as alternatives to restarting weak placements.

## December 25 campaign QA, late morning Pacific

This pass supersedes the earlier bid, status and review decisions below.
Use first downloads where attributable. Today's early stops use cost per
click as a screening measure. They establish no install or purchase winner.
No new funding. Recheck delayed outcomes before reusing any paused concept.

### Apple Ads

Reviewed 20 campaigns. Twelve running manual campaigns, four running
automated campaigns, two paused and two ended. Read back 106 manual
keyword bids after edits. Group changes left existing overrides intact.

| Active manual targeting | Previous maximum per tap | Verified maximum |
| --- | --- | --- |
| US Competitor Exact, Super Auto Pets and Cookie Run Kingdom | $3.60 and $2.20 | $1 each by owner request, both running after brief pause |
| Other four competitors | $1.50 | $0.75 each. Group default remains $0.45 |
| A11 (39), A12 (12), A16 broad (8) | $1.50 | $1 at group and keyword levels |
| A13 (22), A14 (13) | $2 and $2.50 | $1 at both levels |
| A18–20 (two each) | $1.65 | $1 at both levels |
| A15 Search Match on, US Search Tab | $1.50 and $2 | $1 each |
| A17 Canada similar categories | $1 | Unchanged |

Use $0.50–0.75 for exploratory competitors and $0.75–1 for genre terms.
Reserve up to $1.50 for very high intent. Require demonstrated downstream
performance above that. Never chase recommended bids just to trigger spend.
US, UK, CA and AU target CPA $2.50, $2.60, $2.25 and $2.20 respectively
are acquisition targets. They impose no hard tap ceiling. Left unchanged.
Search Tab supplied the only attributed install. Compare its new cost
against the $19.46 baseline. Reassess A16 after cheaper taps. Keep US
Product Pages and Today Tab paused. Check inactive bids before any restart.

### Cross-platform decisions

- Reddit Dec 1–24 plus Dec 25 partial. Removed the R17-only report
  selection. Verified all 47 ad IDs have the right Apple app and a tag.
  Six legacy rows share one token. R3 $22.35/42 clicks and R4 $22.01/50
  before placement changes. Apple Dec 23 UTC reports 12 and 14 tagged
  sheet views respectively. No newer detailed event day at refresh.
  R5 $18.24/27 ($0.68) paused and verified inactive. R6 $16.23/29
  retained. R7/8 groups inactive. No evidence to cut R9–24 at this spend.
- Adopted Reddit's Feed plus Conversations on R3 and R4. Score 74 to 92.
  Start a new reporting period after the change, retaining R3 automatic
  and R4 manual targeting. R3 US iOS verified with desktop and Android
  excluded. R9–24 show lowest-cost CPC and $20.83 lifetime each. R17–20
  cover targeting, placements and shorter text. R21–24 cover four creative
  variants. Check delivery before duplicating. No web pixel for store links.
- Meta maximum through Dec 25. Paused Gameplay and verified Off on reload.
  41 link clicks / 1,134 impressions, 3.62% CTR, $0.45 CPC vs Price
  56 / 812, 6.90%, $0.26. Both had cleared $10. Early termination affects
  the formal split. Keep Price, M1 Three Free and M2 Pay Once active.
  All had blank installs on one-day click. Score 94 after change.
  Incremental attribution is a future comparison when viable, locked on
  the current offer split. Owner verification warning remains. Left drafts alone.
- Google Dec 1–25 partial. Paused G7 $10.13/80 clicks vs G2 $24.41/331
  and G6 $33.33/477. Verified G6 actual total budget $40 despite stale
  $265 name. Both alternatives have tagged Apple arrivals. No increase
  for learning or low-budget warnings. G1/G4 off, G3 ended, G8 off.
  Score 86.1%, measurement +11 points. Tenjin link Active but app setup
  reports no connected third party. Only YouTube subscriptions and
  follow-on views in All actions. Do not use these as downloads.
  See [trailer QA and G5 hold](StoreConversion.md#trailer-comparisons).
- [TikTok T6](InstallCampaigns.md#december-25-tiktok-verification) under
  review at $0. Five captions by six videos, install goal, no extra spend.

For each launch inspect the live account, filters, budget type, overage,
end date, OS, market, objective, signal availability, placement, each URL
and tag, actual media and text, native disclosures and final preview.
Reopen after saving. Record deviations from the control and actual spend.
Do not infer native presentation from a direct App Store link.

## December 25 morning Pacific

See the
[store read](StoreConversion.md#december-24-apple-reconciliation)
and [dedicated TikTok pilot](InstallCampaigns.md#december-25-tiktok-verification).
Keep R3/R4 and G2/G6 through the next matched store report. Each has
cleared $20 and shown store arrivals. None has a verified campaign CPI.

| Source and reporting window | Evidence | Decision |
| --- | --- | --- |
| Google Dec 1–25 partial | G6 $32.56/463 clicks, G2 $23.74/325, both 86.1%. G4 paused $20.11/171, G7 $9.51/75. G3 ended $6.40 for one click in five impressions. | Let G6 finish Dec 25. Avoid repeating Discover unchanged. G8 paused. Google still prompts for conversion setup. Recheck after link propagation. |
| Reddit Dec 1–24 | R4 $20.98/47 clicks, R3 $22.06/41, R6 $15.68/27, R5 $17.60/25. | R4 cheapest at 45 cents. Check R5 at $20 against R3 using sheet views. |
| Reddit Dec 25 partial | R16 Germany $0.93/5 clicks, R20 $0.54/2, R17 $0.28/1, R9 $0.80/2. R18 and R19 had 5 and 31 impressions. R10–12 one each. US R21–24 active with blank metrics. | Keep automated baselines. Check delivery before judging the US creatives. R17 was selected in the dashboard, so top totals were filtered. Use individual rows. |
| Meta maximum through Dec 25 partial | Score 96. Gameplay $18.23/1,114 impressions, Price $14.34/799. M1 one impression at $0, M2 preparing at $0. Install results blank. | Keep split intact. Review Gameplay at $20. Check advertiser verification notice before it becomes mandatory. |
| TikTok Nov 26–Dec 25 partial | T5 $19.32/181 destination clicks, 10.7 cents each. Old traffic $145.68/1,876. | T5 downloads unknown. Verified both traffic campaigns paused before a single $25 manual credit. T6 under review, $0 spent. |
| Apple Ads Dec 1–25 UTC partial | 20 campaigns, $62.12, 7,659 impressions, 47 taps. US Search Tab $19.46/11 taps supplied the sole tap-through install. First download unconfirmed. | US Product Pages stays paused ($20.46/16 taps). A16 $11.78/10 and A17 $6.71/8 remain below review spend. |

All four automated search campaigns still had zero impressions despite
$66–75 daily budgets. Check eligibility and CPA targets before raising
budgets. A12–15 had 1/1/4/2 impressions respectively. A18–20 had none.

US Competitor Exact had 51 impressions and no taps. Four existing terms
bid $1.50 each despite the $0.45 group default. From 141 storefront
recommendations, added and verified two running exact matches at Apple's
suggested maximum CPT, `[cookie run kingdom]` $2.20 (popularity 4/5)
and `[super auto pets]` $3.60 (3/5). Keep $7.14 daily and Dec 28 end.
Compare incremental taps and downloads by term. Avoid bulk additions.

## December 24 decisions

Review each creative within its audience after $20–50. Give sparse variants
a separate turn if pooled delivery starves them. Keep platforms in rotation.
Prioritize cost per first download and the route from click to store arrival.
Losses are acceptable. Track proceeds for context. Use the [campaign review](#repeat-or-stop)
and [purchase funnel](PurchaseFunnel.md) to decide what to repeat.
Record spend before each change and separate prepaid balance from media cost.

| Scope | Evidence and follow-up |
| --- | --- |
| TikTok through Dec 23 Pacific | $140 for 1,686 destination clicks. Paused Broad 90s ($25.15/74 vs 32s $4/112) and Tabletop Blood Countess ($29.57/214 vs Wizard $9.10/143). Kept Tabletop Treant ($20.76/242). |
| TikTok Dec 24 late morning Pacific | $145.27/1,861 destination clicks since Nov 26. One $25 top-up earlier, $19.70 cash observed in Billing. Tabletop ended, Gaming paused. Rotated out Broad Wizard ($30.18/507) after comparing Broad 32s ($7.59/257). Verified paused after reload. Initially kept 32s, Staff and Companion active. T5 supersedes this decision. The openings had only 9 and 8 impressions. Check delivery separately before replenishing. |
| Apple Ads month to Dec 24 UTC | Before rotation, $34.38/26 taps and zero reported installs. Paused US Product Pages ($20.46/16). Kept A16 broad ($8.24/7), Search Tab ($3.98/2), Card RPG ($1.70/1). A15 showed twice without a tap. Recheck A12–14 after Dec 25. |
| A17 replacement | Verified running in Canada on Product Pages, similar categories, all eligible users. $1 max CPT, $4.15 daily average Dec 24 to Dec 29 midnight Pacific. [Scheduled cap](https://ads.apple.com/app-store/help/bids-and-budget/0016-manage-budgets) under $25. Compare installs and actual tap cost. Country and bid both changed. First read after rotation gave $0.53 for one tap from 19 impressions and no reported installs. Exclude from US tests. |
| Google Dec 1–24 | $87.96/868 clicks including paused G1. G6 $26.92/393, G2 $18.43/251, G4 $18.69/156, G7 $3.41/19. G3 no delivery and G5 pending. G6 leads tagged YouTube arrivals. Original $265 total superseded below. No increase on click evidence. |
| Reddit Dec 1–23 plus Dec 24 partial | R4 $19.25/41 clicks, R3 $17.55/31, R6 $13.25/20, R5 $14.50/18. Keep running. Review R4 first at $20 and compare R5 to R3. R7 and R8 have no active groups. |
| Meta through Dec 24 | Active Gameplay $13.21/847 impressions, Price $7.78/457. No install counts shown. Keep both $50 lifetime limits pending the first review. |
| Sales and Trends Pacific | Dec 23 first app units 25 worldwide, 17 US. Four paid US unlocks, $19.96 gross and $14 proceeds. Dec 22 had 24, 16 and three respectively. Keep UTC Analytics and preorders separate. |

Afternoon Pacific check. T5 was active with zero impressions and no spend.
Keep the existing balance isolated to T5. Check schedule, review, available
balance and delivery before expiry. No new payment. A12–14 are scheduled for Dec 25. A15 had two. A16 had 329. G3 has no evidence to judge at expiry.
Check Discover inventory and eligibility before retrying. G6 costs 6.85 cents
per click versus G2 at 7.34 and G4 at 11.98. Keep G6 through the next review.
No new performance pauses this pass. The two [trailer comparisons](StoreConversion.md#trailer-comparisons)
are separate from source G6. Check the four approvals together before Dec 26.

### December 24 follow-up, about 2:45 pm Pacific

- Reddit Dec 1–23 plus Dec 24 partial, spend and clicks. R4 $19.71/43,
  R3 $18.85/34, R6 $14.07/22 and R5 $14.50/18. Retain R4 and R3 for
  their tagged sheet arrivals. Compare R5 against R3 after $20.
- TikTok T5 ad and group both active, $0 and zero impressions. No explicit
  bid cap shown. No evidence yet on the new destination. No top-up.
- Apple Ads observed $35.91/28 taps with zero reported installs across
  placements. A17 Canada accounted for $1.53/2. Preserve the US Product
  Pages pause and evaluate A17 separately.
- [Click to first download](../../Attribution/README.md#click-to-first-download)
  is the current focus. Check [device-specific results](StoreConversion.md#us-referral-baseline-before-the-split)
  before changing funding. Keep existing offer artwork and copy.

### December 24 changes around 3 pm Pacific

- G6, 423 clicks for $27.96 in the table, $27.97 spent in settings.
  Reduced lifetime budget from $265 to **$40** and closed the window at
  Dec 25 in one save. The earlier Jan 15 end required at least $115.
  Read back the effective amount and dates. The original name still
  says $265. Leave the separate [trailer arms](StoreConversion.md) alone.
  G2 $19/264, G4 $19.31/161, G7 $3.42/19. No budget increases.
- T5 app traffic started delivering. Six impressions, two destination
  clicks and $0.45 spent. Earlier zeros did not establish a bid issue.
  No top-up. Look for TikTok sheet traffic after cutover, allowing for
  untagged traffic, overlapping reporting windows and old ad clicks.
- Reddit R9 is active. R4 supplied the ads and feed placement. US iOS,
  manual StrategyRpg, StrategyGames and JRPG instead of the two
  deckbuilding communities alongside StrategyRpg. Check
  `trinket-r9-free` and `trinket-r9-once` separately in Apple's reports.
  The inherited schedule ends Dec 28 at 1:30 pm Pacific. Saved group
  lifetime $20.83, maximum $25 with Reddit's displayed 20% allowance.
  The duplicate initially entered processing with the inherited $41.66
  group amount. Switched it off immediately, saw no reported spend and
  verified the corrected group before switching it back on. Recheck for
  delayed spend. Treat Duplicate → Save as submission. Edit the group
  and ads before saving any future copy.
- The Dec 24 round below supersedes the initial hold on more audiences.
  The app destination and click count cannot establish a sheet opening.
  See [dedicated install campaign checks](InstallCampaigns.md).

### December 24 staged round

Keep the current app icon throughout. Show new creative in chat with the
test ID, without waiting for signoff. Reuse existing media. No new trailer.
No overall campaign budget ceiling. Allow up to $25 per new experiment.
Keep fixed end dates. Review each test on performance. Separate payments
and top-ups from campaign settings. R10–20 have $275 in combined maximum
exposure. Record actual spend separately.

Reddit US iOS manual feed. Each group shares $20.83 lifetime across both
R9 ads ($25 ceiling including the displayed 20% allowance). Dec 24 at
7:30 pm to Dec 28 at 1:30 pm Pacific. All six ads showed Active before
start. All three campaigns showed Active after start. Check impressions.
R10 A's interim missing-group warning cleared. Do not duplicate.

| Campaign | Communities | Apple campaign tokens |
| --- | --- | --- |
| R10 | StrategyGames, Polytopia, IntoTheBreach | trinket-r10-free, trinket-r10-once |
| R11 | FinalFantasy, dragonquest, octopathtraveler | trinket-r11-free, trinket-r11-once |
| R12 | darkestdungeon, AcrossTheObelisk | trinket-r12-free, trinket-r12-once |

Compare combined group cost per first download, then cost per sheet view.
Check delivery by ad before interpreting copy differences. Reddit allocates
the split. R10 overlaps R9 on StrategyGames. Avoid causal claims.

US iPhone App Store Connect baseline, latest standard revisions, UTC.
Search recorded 63 views and 6 first downloads Dec 22, then 29 and 3
Dec 23. Browse recorded 67 and 0, then 58 and 1. Count product and sheet
views, exclude preorders and redownloads. These totals include paid
exposure. Compare daily counts alongside Apple Ads spend and rating count
after the round. Do not subtract taps or attribute organic lift to paid ads.

### Recommendation-first baseline on every platform

Evaluate platform recommendations early. Prefer an automated baseline
where it can reach eligible players with appropriate creative. Treat
90–100% as a diagnostic target. Skip suggestions that undermine quality,
measurement or cost per install. Record the tradeoff once. Compare like
dates, objective, audience and destination when estimating an effect.

Dec 24 evening Pacific. Reddit accepted R13–20, one ad per campaign,
$20.83 lifetime each plus up to 20% overage, under $25 total each.
Dec 24 8 pm to Dec 28 1:30 pm Pacific. Check delivery after processing.
Same Ranger and Fox press image, existing thumbnail, both AI disclosures,
Download CTA and direct App Store links. StrategyRpg, StrategyGames and
JRPG were suggestions for auto targeting and constraints for manual.
The Canadian comparisons overlap and are not randomized.

| Reddit test | Audience | Placement | Editor score | Apple token |
| --- | --- | --- | --- | --- |
| R17 CA baseline | Auto | Auto | 93% | trinket-r17-ca |
| R20 CA short headline | Auto | Auto | 95% | trinket-r20-ca |
| R18 CA | Auto | Feed | 73% | trinket-r18-ca |
| R19 CA | Manual | Feed and Conversations checked explicitly | 88% | trinket-r19-ca |
| R13 CA | Manual | Feed | Unrecorded | trinket-r13-ca |
| R14 UK | Manual | Feed | Unrecorded | trinket-r14-uk |
| R15 AU | Manual | Feed | 68% | trinket-r15-au |
| R16 DE | Manual | Feed | Unrecorded | trinket-r16-de |

At 8:01 pm R20 showed Processing, R13–19 Not delivering and R10–12
Active. R17's ad was Active but its group still said Ad group not started.
Reopened the saved group and confirmed automatic targeting, both Feed
and Conversations, Canada, $20.83 and the scheduled dates. Verify actual
impressions on the next review before reacting to the start status.

R19's name says Auto placements. The selector reverted when switching
panels, so both boxes were verified before Save. Inspect actual delivery
by placement. Reddit's 26% lower cost estimate is unverified for Trinket.
R20 uses “Three chapters free. One purchase for the rest.” Compare with
R17 for Reddit’s under-50-character suggestion. R10–12 already have two ads.
Compare campaign budget optimization when groups can share a cap.

| Platform | Evening check and next comparison |
| --- | --- |
| Apple | No recommendations. Four Maximize Conversions campaigns running with zero impressions US, UK, CA and AU. A15 Search Match two impressions. Month to date UTC $55.91, 7,270 impressions, 41 taps and one tap-through install from US Search Tab ($19.46, 11 taps). A16 $8.94/8 taps. A17 $3.35/4. Recheck automated delivery before new exact terms. |
| Meta | Opportunity score 93. Incremental attribution suggested for a new campaign. Check iOS app objective eligibility before testing. Keep current split intact. |
| Google | 84.9%. Conversion tracking +11 points. Verify first opens before bidding. Test image optimization and existing alternate orientations outside matched store splits. Skip customer list imports. |
| TikTok | Optimization 92%. Budget and more creatives +4 each. $22.86 today, $2.14 available. No top-up. TikTok still showed Pending verification for the Tenjin connection after Tenjin verified ownership. Use multiple existing clips in the next funded automatic app test where supported. |

R13–16 submitted before the new baseline policy. English
“Play three chapters free. Unlock the rest with one purchase.” German “Spiele drei Kapitel kostenlos. Schalte den Rest
mit einem einzigen Kauf frei.” Dec 24 Apple lookup confirmed
German copy in DE and English in CA, GB and AU. All four listed 1.2.1
with zero ratings each. US listed 1.2.1 with four ratings.

### December 24 evening submissions, Pacific

No aggregate experiment ceiling. Retain the $25 limit per new test and
review after $20. Compare measured costs, keep suppressed rows unknown
and separate approval, delivery and actual spend.

**Reddit US iOS.** R10–20 showed Active on the later check. R21–24
all showed Active by 8:39 pm. Delivery volume unconfirmed. Scheduled
Dec 24 8:30 pm to Dec 28 1:30 pm. Each scored 95% with
R20's suggestions, automated targeting and automatic Feed and
Conversations. Same thumbnail, AI labels and Download CTA. $20.83
lifetime each plus up to 20% overage. Compare the whole image and
headline pair. Overlapping auctions make results directional.

| Campaign | Press image | Headline | Apple token |
| --- | --- | --- | --- |
| R21 / C1 | [fox](../../Website/press/previews/fox.jpg) | Who’s coming to the dungeon? I’d take the fox. | trinket-r21-us |
| R22 / C2 | [rogue](../../Website/press/previews/rogue.jpg) | One hand. One Rogue. Who’s your companion? | trinket-r22-us |
| R23 / C3 | [knight-bear](../../Website/press/previews/knight-bear.jpg) | My Knight brought a bear. They share one hand. | trinket-r23-us |
| R24 / C4 | [wizard](../../Website/press/previews/wizard.jpg) | A turn-based RPG for the train. Play offline. | trinket-r24-us |

**Meta.** Published A/B test, Dec 25 midnight to Dec 29 midnight.
Cost per mobile app install, $25 lifetime per campaign, US iOS 14+,
broad, highest volume, Advantage+ app and placements. The editor
reported recommended setup with no further recommendations. Standard
attribution was locked. Both use the same six assets and $4.99 full
unlock headline. Compare the primary text strategies including Meta's
automated edits and media allocation. Use Experiments for the split
window since M1 was published first. The separate Gameplay ($15.83
for 994 impressions) and Price ($10.31 for 603) campaigns overlap.
Neither showed an install figure. Leave unrelated drafts untouched.

- M1 “Three chapters free. $4.99 unlocks the rest.”
- M2 “Pay once, play offline. Try three chapters free, then unlock the rest for $4.99.”

**Apple US Search Results.** Confirmed scheduled Dec 25 midnight to
Dec 30 midnight, $4.15 daily average each for five days. Default page,
all eligible users, manual exact, $1.65 max CPT, Search Match off.
All six keywords showed one popularity dot out of five. Compare
delivery and tap-through installs to A15, A16 and Maximize Conversions.
Discovery exclusions unchanged. Check search-term overlap before
attributing differences to targeting.

| Campaign | Exact terms |
| --- | --- |
| A18 Companion | pet rpg, animal companions |
| A19 Short Sessions | casual turn based rpg, bite sized rpg |
| A20 Offline Travel | airplane games offline, travel rpg |

App Store preflight at 8:37 pm verified five approved trailers. Nine
pages still waiting for review, including Fox, Rogue and Control. Hold
S1 and V1. Preserve the scheduled V2 and V3 splits.

- Next English listing candidate “Turn-Based Fantasy RPG”. Keep icon and
  other metadata fixed during the screenshot and trailer comparisons.
  Reserve featuring and event submissions for a real qualifying update.

### December 24, 4:16 pm Pacific

- T5 active, $3.54 of $25 lifetime, 121 impressions, 19 destination
  clicks, $0.19 per click and 15.70% CTR. Other groups paused. Retain
  T5 through its scheduled end without adding funds. TikTok's zero
  conversions cannot measure installs with SDK verification pending.
- Google Ads preview returned zero Firebase iOS or GA4 actions. The
  Analytics picker also remained empty. G8 stays paused through the
  [link processing check](InstallCampaigns.md#google).
- Refreshed Apple data through Dec 23 UTC only. Pre-T5 US iPhone
  baseline for that day, all app referrals combined, 141 sheet views
  and five first downloads versus 630 product views and one first
  download. Detailed untagged sheet views included 40 from TikTok
  and 32 from [TikTok Pro - Events](https://itunes.apple.com/lookup?bundleId=com.ss.iphone.ugc.tiktok.pro&country=US).
  Preserve separate referrers. Neither row identifies a campaign.
- Check Dec 24 and 25 UTC separately. T5's scheduled window spans
  20:03 UTC Dec 24 to 20:03 UTC Dec 25. Both daily rows include time
  outside the test. Compare the two referrers and surfaces with the
  same device filter. Keep cost per first download unknown when no
  matching campaign download is reported.

### December 24 evening Pacific

- Google Dec 1–24. Paused G4 Shorts auto at $20.10 for 171 clicks
  (11.75¢) and confirmed after reload. G2 in-feed $20.74/297 (6.98¢)
  and G6 search audience $28/427 (6.56¢) stay live. US iPhone YouTube
  referrals on Dec 22–23 UTC showed 104 tagged product views for G2
  and 169 for G6. Treant's 12 views share a token with G1. Neither
  lifetime click counts nor the reused tag supports a conversion rate.
  Keep the existing G7 price creative as the Shorts replacement ($5.29
  for 37 clicks, $25 total cap). G3 has two impressions. G8 stays off.
- Reddit Dec 1–23 plus Dec 24 partial. R4 $20.21/45 and R3 $20.46/37
  both retain tagged sheet evidence. R5 $14.95/19 and R6 $14.57/23
  remain below review. R9 group and both ads active with blank metrics.
- TikTok T5 active at $13.47, $0.16 destination CPC. No top-up.
  [Tenjin mapping](InstallCampaigns.md#tenjin) changed during the test.
  Meta Price $9.82/575 impressions and Gameplay $15.31/964. Both active
  with blank install columns. No budget increases.
- Apple reports still end Dec 23. Sales reconfirm 25 worldwide app units,
  17 US and four paid US unlocks. Apple Ads requested Touch ID.
  Tenjin's $36.74 Apple spend cannot establish A17 installs or delivery.

### Tenjin spend check

Nov 24–Dec 24, exported about 7 pm Pacific. Matched all five channel
totals to 26 rows including six with zero cost. The $392.54 is historic
spend already reflected in platform reports. The import lags native
dashboards. Network installs displayed zero and tracked installs were
blank. Neither establishes zero Apple downloads.

| Channel | USD | Network clicks or taps | Readout |
| --- | ---: | ---: | --- |
| Apple Ads | 36.74 | 29 | A17 Canada $2.35 for 3 taps on 56 impressions. A16 $8.24 for 7. Keep separate. |
| Google Ads | 94.54 | 979 | G4 paused after this reporting window began. G6 still leads on click cost among active tests. |
| Meta | 24.76 | 75 | Price $9.65/42 vs Gameplay $15.11/33. Price has half the click cost. Keep both through review. |
| Reddit | 80.55 | 147 | Preserve both generic ad group rows. Use native totals above for thresholds. |
| TikTok | 155.95 | 1,944 | T5 $10.27/68 here versus $13.47 in Ads Manager. Never combine snapshots. |

US iPhone app referrals Dec 22–23 UTC. Only 3 of 1,425 product page
views and none of 210 sheet views were below iOS 18. All visible
detailed TikTok and YouTube product rows met the OS minimum. This
rules out an old OS as the main explanation among recorded arrivals.
It says nothing about clicks that never reached Apple. Summing Apple's
row-level Unique Counts gives 1,166 and 202 respectively. Those sums
can repeat people across rows. Repeated views alone look unlikely to
explain the gap between two product and nine sheet first downloads.
Keep the [surface comparison](StoreConversion.md#us-referral-baseline-before-the-split)
observational.

### Native store destinations

For new, resumed and replacement ads, use the native iOS store sheet whenever
available. Pause superseded website versions even below $20 and preserve their
history. Skip paid web controls. Where rendering is platform-controlled, use
the app destination and verify delivery separately in Apple's Page Type report.
A CTA, store link or install objective alone cannot establish a sheet view.
Use a direct store URL only where the app route is unavailable. Keep the
$25 ceiling per new experiment and avoid refilling a shared balance by default.

December 24 Pacific routing audit:

- TikTok Audience tests paused at $145.50 cumulative. All old website ads
  stay off. Traffic20261224120313 / T5 US Adults iOS App Store submitted,
  initially under review, later active. $25 lifetime, Dec 24 12:03 to Dec 25 12:03 Pacific.
  US 18+, TikTok only, 32s Short, app traffic optimized for clicks,
  Apple App Store, deep link off, enhancements off. Verified the saved
  AI art disclosure in the caption. Select the asset disclosure on future
  uploads before submission. No new payment. Check actual delivery and
  sheet views before allocating more. No distinct T5 token surfaced.
- Reddit R3/R4 produced 26 tagged US sheet views on Dec 23 UTC. Keep
  their direct store format for R5/R6. Verify each token separately.
- Meta Price and Gameplay use app installs. Gameplay spot check confirmed
  Apple App Store and Install now. Sheet rendering remains unverified.
- Google App installs recognized Trinket but requested a download action.
  The iOS import choices require Analytics or a third party. No sheet
  selector verified. Keep direct store links as fallback pending eligibility.
- Apple Ads already runs inside the store. Keep its reporting separate.

### Install and purchase tests without a measurement partner

December 24 Pacific. Build 24 of 1.2.2 reached TestFlight only. Both
App Review slots were occupied by product pages. The developer chose
one combined 1.2.3 release. Preserve the nine-page batch and prioritize
the app ahead of the six caption pages. See [release evidence](InstallCampaigns.md#combined-123-release).
No live postbacks verified. Keep third-party SDK sharing off.
See the [referral baseline](StoreConversion.md#us-referral-baseline-before-the-split)
for the Dec 22–23 Apple exports. Meta arrival remains unconfirmed.
[AcquisitionConversion](../../Packages/TrinketAppState/Sources/TrinketAppState/Purchases/AcquisitionConversion.swift)
is the sole conversion writer. Apple [bridges StoreKit updates](https://developer.apple.com/documentation/adattributionkit/adattributionkit-skadnetwork-interoperability)
to AdAttributionKit. Disable competing conversion writers before connecting
another event source. Only eligible signed ads can generate postbacks.

| Fine / coarse | Action | Interpretation |
| --- | --- | --- |
| 0 / low | First observed open | Start attribution. Count installs from first postbacks, including installs subsequently upgraded to paid. An app update alone is no evidence of a new install. |
| 1 / high | Original paid Full Game delivery after that open | Production, verified, positive price, no offer, revocation or family share. Count once. No dollar estimate. Reconcile refunds and proceeds with Apple. |

The public build sends no IDs or receipt data to an ad SDK. Never infer zero sales from delayed
or suppressed values. Do not add postback counts to App Store downloads.
Before rollout, check production eligibility, privacy disclosures, the
mapping and a signed-ad test on device. Record the first shipping build and date. Keep older traffic out of the
comparison. Use the 32s clip and a single audience for the
first eligible install campaign. Compare first downloads per dollar and
cost per reported paid unlock against comparable cohorts before scaling. Record changes
in destination and bidding together. Never attribute the difference to one alone.

### 1.2.3 measurement without prompts

Use the [local Apple reports](../../Attribution/README.md) with fresh
exports. No new hosting, identifier collection, tracking or analytics prompt.
The 1.2.3 project routes winning SKAdNetwork copies to [Tenjin](InstallCampaigns.md#tenjin-support-and-prompt-free-reporting).
Keep partner callbacks off and check receipt after release. Use Apple's
[campaign tokens](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links)
where supported, including on native sheets. Dashboard metrics may be
suppressed below five. Review new data after at least 24 hours.
Do not substitute a web destination to recover attribution.

TikTok rejected Trinket as unverified for dedicated iOS delivery.
[Verification](https://ads.tiktok.com/resources/help/article/how-to-generate-a-tiktok-app-id?lang=en)
requires an eligible integration. Both app API generations require
allowlisting. The app-specific 2.0 schema does not mark customer fields
mandatory. SDK 1.7.2 attaches a persistent UUID and vendor ID even to
manual events. Disabling uploads defeats verification. Do not forward
player events or replay Apple aggregates.

| Platform | Action and current constraint |
| --- | --- |
| [Apple Ads](https://ads.apple.com/app-store/best-practices/maximize-conversions) | Existing Maximize Conversions tests target downloads. Inspect first downloads and redownloads separately. Promote converting queries to exact and exclude those exact terms from discovery. Compare paid-page proceeds manually. |
| [TikTok](https://ads.tiktok.com/resources/help/article/how-to-integrate-tiktok-app-events-sdk) | Pending app verification, no events. Direct SDK verification requires real events. SKAN value 1 to Purchase accepted as a draft. Discarded because applying warns of a 72-hour pause. Schedule away from live tests. Do not use default zero dollar bounds for ROAS. |
| [Google](https://support.google.com/google-ads/answer/13286653?hl=en) | G8 paused pending a download action. See [Firebase status](InstallCampaigns.md#google). The standalone [on-device library](https://developers.google.com/app-conversion-tracking/api/integrated-conversion-measurement) still requires an event pipeline. Check the [SKAN report](https://support.google.com/google-ads/answer/14892597) only for eligible App campaigns. Separate modeled from observed values. Map fine values through Analytics or the Ads API. Mapping alone cannot create biddable actions. Check [budget guidance](https://support.google.com/google-ads/answer/6167156?hl=en) before splitting pilots. |
| [Meta](https://developers.facebook.com/docs/app-ads/measuring/measuring-installs-and-in-app-conversions/) | Trinket passed the iOS 14+ eligibility check. Its inactive dataset has never received events. Custom SKAN setup blocks mapping until events arrive. Keep direct event uploads off. Check Apple-attributed installs separately from modeled results. Keep Price and Gameplay separate. |
| [Reddit](https://business.reddithelp.com/articles/Knowledge/app-install-ads) | Native app optimization requires a partner. Use separate feed and conversation tokens and manual allocation by Apple outcomes. |

## December 23 delivery checks

Start with `~/.local/share/trinket/launch-reporting/2026-12-22/`.
`Baseline.md` records the reporting windows. Check `Campaign-changes.md`
for edits and `Measurement.md` for campaign tokens and conversion limits.
Refresh the dashboards before using these observations. For acquisition,
compare cost per first-time download. When downloads are unavailable, report
destination clicks and cost per click separately. Impressions measure delivery.
Compare the deepest reliable outcome using the repeat decision below.

| Channel | What to check next |
| --- | --- |
| Apple Ads | Today Tab paused. US, Canada, Australia and UK automated search started December 22 and end December 29 at midnight Pacific. Daily averages are $75, $67.50, $66 and $75 respectively. A10 runs at $75 daily until December 25 at midnight Pacific. Check overlap with manual campaigns, actual credit and custom page fallback. Daily averages and CPA targets can be exceeded. |
| Google and YouTube | G1 paused at $20.45 for 48 clicks. G7 paused Dec 25 after $10.13. Compare qualifying spend with the January 25 offer deadline and check the January 5 verification prompt. Subscription and follow-on view conversions cannot measure game purchases. |
| Reddit | Split comparisons at the price and buy-once edits. Preserve campaign tokens. Treat observational comparisons separately. |
| TikTok | Separate the shared chapters token from the Countess and Wizard tokens. Read creative performance in TikTok when Apple pools variants. Check ad group state before interpreting Treant results. |
| Meta | Check the Mobile App Install campaigns for gameplay and price. Both were active December 23 with $8.92 and $1.65 spent respectively and no install count shown. Confirm delivery and install signals before judging results. Keep the earlier Sales draft separate. |
| PixelPicked | Track the booked organic vote separately from paid inventory. |

### A11 US Search Results

December 23 Pacific. All five core exact terms were running. US Card RPG
Exact had turn based rpg and offline rpg at $1.50, turn based strategy and
fantasy rpg at $0.75. Single player rpg was paused there but running in A10
at $1.50. Recheck after the original campaigns end.

A11 RPG intent exact started December 23 with 39 exact phrases.
Apple showed Running, $0 spend, 0 impressions and 0 taps at setup. Default
page, all eligible users, Search Match off, $1.50 max CPT, $4.15 daily
average shared until December 28 at 12 am Pacific. Keep the $25 test cap.
This is a delivery check. Allocation depends on auctions. Check search
terms for overlap and measure first tap-through downloads and cost by keyword.
Do not assign unattributed default-page purchases to A11.

| Theme | Exact keywords |
| --- | --- |
| Turns | turn based strategy rpg, turn based tactics, turn based tactical rpg, turn based fantasy games, turn based adventure, turn based battles, turn based combat games, turn based role playing games, turn based dungeon crawler, turn based roguelite |
| Offline | offline turn based rpg, offline turn based strategy, offline fantasy rpg, offline adventure rpg, offline role playing games, offline tactical rpg, offline dungeon crawler, rpg no ads, no wifi rpg, offline rpg no ads |
| Solo | single player fantasy rpg, single player strategy games, single player adventure games, single player role playing games, solo rpg, solo adventure games |
| Casual and fantasy | casual rpg, casual strategy games, casual turn based games, fantasy strategy games, fantasy role playing games, hero rpg, party based rpg, team based rpg, adventure rpg, tactical strategy games, roguelite rpg, dungeon adventure games, hero strategy games |

### A12 through A16 US delivery tests

December 23 Pacific, changes complete by 5:16 pm. Before changes Search
Results had four impressions (three original, one competitor), no taps or
spend. All five new campaigns showed $0 and zero impressions at setup.
Use US Search Results, all eligible users, default page, manual bids and
$4.15 average daily per campaign. Each has a $25 experiment ceiling. Dates
below are Pacific with midnight cutoffs. Verify first delivery separately.

| Campaign | Max CPT | Window | Initial status |
| --- | ---: | --- | --- |
| A12 Base Exact | $1.50 | Dec 25 to Dec 30 | On hold, scheduled |
| A13 RPG Exact | $2 | Dec 25 to Dec 30 | On hold, scheduled |
| A14 Strategy Exact | $2.50 | Dec 25 to Dec 30 | On hold, ad group start date not reached |
| A15 Manual Search Match | $1.50 | Dec 23 to Dec 28 | Running |
| A16 Broad Discovery | $1.50 | Dec 23 to Dec 28 | Running |

The rows below also give the immediate bid changes in US Card RPG Exact
and A10. Original bids in the first column, new bids in the table above.
All 43 active original rows and five A10 rows verified. Original paused
duplicates of single player rpg and offline strategy games remain paused.

| Destination and prior CPT | Exact terms |
| --- | --- |
| A12 from $0.75 | strategy cards, rpg card games, card games rpg, card battle, card roguelike, roguelike card games, roguelike deckbuilder, deck builder games, deck building, deckbuilding, dungeon cards, card adventure |
| A13 from $0.75 | fantasy rpg, offline rpg games, rpg games, role playing games, fantasy adventure games, dungeon crawler |
| A13 from $1.50 | turn based rpg, turn based rpg games, offline rpg, deck builder rpg, deck building games, card battle games, deckbuilding games, deck builder, single player card games, offline card games, turn based card game, offline card rpg |
| A13 from A10 $1.50 | single player rpg, offline games no ads, no ads games, games without ads |
| A14 from $0.75 | turn based strategy, turn based strategy games, turn based combat, turn based games, turn based roguelike, strategy rpg |
| A14 from $1.50 | tactical rpg, card strategy games, strategy card games |
| A14 from A10 $1.50 | offline strategy games |
| A14 from $2 | fantasy card games, card rpg, card battler |

Single player strategy games rose from $0.75 to $1.50 in the original and
also runs in A11. Flag the overlap until the original ends. Competitor
Exact raised dawncaster, dicey dungeons, night of the full moon and slay
the spire from $1 to $1.50. Search Tab rose from $1.60 to $2 after 80
impressions without taps. No existing budgets or CPA targets changed.

Only A15 enables Search Match among these five, without positive keywords.
A16 broad seeds are turn based rpg, turn based strategy, fantasy rpg,
offline rpg, single player rpg, casual rpg, tactical rpg and turn based combat.
Both discovery campaigns exclude the same 90 exact phrases (A11 through
A14 plus competitor terms). Check query overlap with automated campaigns,
close variants and each other. Compare delivery, actual CPT and first
tap-through downloads per term. Different keyword mixes confound bid effects.
Isolate results from the paid page tests and keep unattributed unlocks separate.

## Store page and measurement

The custom page matched the U.S. English default page on December 1.
Recheck parity after listing changes. Keep the randomized default-page
test separate from the [custom product page](https://appstoreconnect.apple.com/apps/6811284921/distribution/productpages/eb25b38e-b7ea-4c51-8ff5-f07efcd40826).
The private link register is
`~/.local/share/trinket/social-launch/2026-11-26/App-Store-Campaign-Links.md`.
Preserve separate paid and organic links.

- [ ] **Agents · confirm attribution after launch.** On an iPhone, open the
  final placement preview or destination and verify the native store
  handoff. For off-store traffic, keep Apple's `pt` and `ct` parameters
  intact in the outgoing link. Platform UTMs alone do not supply Apple
  campaign attribution. Apple credits eligible first-time downloads
  within 24 hours of the campaign tap. The most recent eligible campaign
  link receives credit. Apple's campaign dashboard requires five
  distinct first-time downloaders and at least five events per displayed
  metric in the selected period. Custom pages have separate thresholds.
  Detailed reports can also suppress rows. Mark suppressed or unavailable figures that way. A
  storefront URL does not geofence delivery.
  [Apple campaign links](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links/)
  · [Custom-page analytics](https://developer.apple.com/help/app-store-connect-analytics/acquisition/custom-product-pages/)
- [ ] **Agents · confirm purchase evidence.** After the first live purchases,
  confirm that the detailed App Store Purchases report supplies the Full
  Game item, page title or campaign, app download date, territory, pre-order
  flag, refunds, and estimated net proceeds. Distinguish pre-order fulfillment
  from new paid acquisition. Use App Store Connect proceeds and the
  platform's actual media spend for cash reporting. Log any promotional
  credit separately so a repeat can be evaluated at normal cost.
  Keep Apple Ads tap-through, view-through,
  new downloads and redownloads distinct. Treat direct installs without a
  page value and default-ad delivery as unallocated proceeds. Apple reports
  organic and paid search together under App Store search, so that source
  total alone cannot allocate paid proceeds.
  [App Store Purchases report](https://developer.apple.com/documentation/analytics-reports/app-store-purchase)
  · [Apple Ads reporting](https://ads.apple.com/app-store/help/reporting/0023-reporting-options-and-definitions)

Use the same acquisition dates and storefront when comparing sources. Keep
unallocated or suppressed rows visible in the readout. A source's install or
purchase attribution assigns credit. Estimate additional sales separately
using the comparable no-spend periods described below.

| Traffic | How to identify installs | How to identify Full Game purchases |
| --- | --- | --- |
| Apple Ads | Apple Ads first-time tap-through downloads by campaign, ad group, ad variation, and keyword where shown. Use the dedicated custom page in App Store Connect for store conversion. | Filter detailed Apple purchase rows by the paid page title and download cohort where available. Purchases with missing page attribution and default-ad fallback stay unallocated to the paid cohort. |
| Off-store paid | Filter App Store Connect by the Apple campaign token for Reddit, Meta, TikTok, YouTube, or PixelPicked. Report each platform's outbound clicks separately from store downloads. | Filter detailed purchase rows by the same paid campaign token. Check the active token map. When variants share a token, use ad-level platform reports for creative delivery and clicks. |
| Organic referrals and store discovery | Filter tagged press, creators, community, and social separately. Use App Store Browse and available referral dimensions for untagged discovery. App Store Search can include paid and organic downloads. | Read tagged revenue by organic campaign and other revenue by available source. Keep untagged search or missing attribution in the mixed or unallocated totals. |

## Repeat or stop

Review on owner request. Leave recurring ad checks off. Log the date, time zone, observed spend,
impressions, destination clicks, store arrivals, first downloads, paid units,
proceeds, changes and next review for each active test. Preserve old results.
Separate credits, cash charges and balance from gross media spend.

1. Compare like audiences, dates and surfaces. Divide gross spend by each
   observed outcome separately. Rank by cost per attributed first download,
   then cost per verified store visit when downloads are unavailable. Use
   CPC to screen ads. Keep paid unlocks as a secondary quality check.
   Missing, delayed or suppressed conversions stay unknown. Do not allocate
   app-wide sales to a network or treat raw clicks as arrivals.
2. At $20–50 per independent test, retain efficient performers even at a loss.
   Pause clear laggards individually. Replace on the same platform when
   there is a useful hypothesis. Isolate one variable for a causal test.
   Give promising low-delivery variants a fair chance before judging them.
   After more than $10 spent, stop clear underperformers early when
   comparable alternatives are stronger. Record early stops as inconclusive
   for formal split tests. Missing attribution alone cannot justify a cut.
   Check eligibility and delivery before funding more. Keep all platforms in
   rotation. Use at most $25 total per new experiment across its arms, with
   no aggregate experiment count limit. No top-ups or uncapped daily spend.
3. Review the [Apple cohorts](../../Attribution/README.md#daily-cohort-check)
   at 7, 14 and 30 days. Keep late downloads separate. Apple Ads may credit
   a download up to 30 days after a tap. Refresh after reporting catches up.
   Repeat promising tests within caps. Require comparable downstream evidence
   before increasing funding. Do not scale on partial days or CPC alone.
4. Monitor US search and browse impressions, unique page visitors and first
   downloads against comparable weekdays before and after each flight. Log
   referrals, rankings where available, ratings, releases, press, featuring
   and holidays. Apple Ads overlaps store discovery. Keep attributed results
   separate. Treat organic lift as a hypothesis until a comparable holdout
   or staggered rollout supports it.

[Apple Ads reporting](https://ads.apple.com/app-store/help/reporting/0023-reporting-options-and-definitions) ·
[App Store Purchases report](https://developer.apple.com/documentation/analytics-reports/app-store-purchase)

### Solo developer measurement

Use Apple exports first. Refresh [local exports](../../Attribution/README.md) on request. Keep campaign-only visits separate from named
referrers. Compare detailed and standard figures without adding them.

Dec 24 Pacific. [Tenjin pilot](InstallCampaigns.md#tenjin) supersedes
the signup comparison. The free account uses the developer’s custom
domain with iCloud Mail. Check that inbox for access and billing notices.
The simulator event is excluded from player results. Keep Apple reports
as the download baseline even once network cost imports are available.

Singular's [TikTok setup](https://support.singular.net/hc/en-us/articles/7175569172891-TikTok-Ads-Attribution-Integration)
requires sending unattributed installs too. Review data flows against the
[privacy promise](../../Website/privacy.html), App Privacy and
[Apple tracking rules](https://developer.apple.com/support/user-privacy-and-data-use/)
before enabling any SDK or postback. Prefer aggregate
[AdAttributionKit](https://developer.apple.com/app-store/ad-attribution/).
Reddit [App Promotion](https://business.reddithelp.com/articles/Knowledge/app-install-ads)
requires a partner. [Google](https://support.google.com/google-ads/answer/16056245?hl=en)
accepts app events from Firebase or a partner.

Estimate additional sales before scaling by cross-checking comparable
no-spend weekdays, keeping major creative or listing changes out of the
window, and logging simultaneous press, featuring, and release effects.
Record ratings and reviews as separate outcomes.
