---
type: execution-plan
status: blocked
reason: Apple is reviewing all four first-round destinations.
created: 2026-12-24
updated: 2026-12-24
expires: 2027-01-20
---

# Trinket US store conversion tests

**December 23, 2026 Pacific, 4:26 pm (December 24 UTC).** All nine screenshot
pages and five trailer pages are waiting for Apple review. Neither paid test
has launched. The four older approved pages have different assets or copy.
No substitution. Recheck every six hours through December 30 at 4:30 pm
Pacific on the launch Mac. Update this plan when review, delivery or results
change. Follow the [workspace workflow](../../AGENTS.md#workspace-and-workflow)
and [verification policy](../Platform/Verification.md).

## First round

| Test | Arm A | Arm B | Single change | Status |
| --- | --- | --- | --- | --- |
| S1 | Fox, Rogue, combat | Rogue, Fox, combat | Swap screenshots 1 and 2 | Waiting for both approvals |
| V1 | Control, original screenshot order | Short Trailer, same screenshot order | Add one iPhone preview | Waiting for both approvals |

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
   anything. Use fresh paused copies of G6, Ad group 1, **Illustrated logo**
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
first delivery, close, and days 7 and 30 after the last included download.
Keep raw exports, campaign IDs, account details and receipts private.
Dashes mean no observation yet. Mark Apple suppression as unknown.

| Arm | Window UTC | Spend USD | Impressions | Clicks | Unique page visitors | First downloads | Unlocks | Net USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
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
[net proceeds rule](LaunchAds.md#repeat-or-stop) before scaling.

**Separate baseline.** On December 23 the existing randomized preview test
showed 485 unique impressions and 1.28% conversion with video versus 465
and 2.26% without. Apple showed 0% confidence. It includes preorders and
cannot be used as an arm in these paid comparisons.

### US referral baseline before the split

December 22 UTC, Apple reports processed December 23. Standard engagement
and download reports (14 and 3) show the following for app referrals only.

| Apple surface | Page views | First downloads excluding preorders |
| --- | ---: | ---: |
| Product page | 761 | 1 |
| Store sheet | 67 | 4 |

Detailed engagement (15) includes 551 TikTok and 99 YouTube product page
views on the default page. The G6 recommendation token accounts for 63
of the YouTube views. TikTok also had 22 store sheet views. Detailed
downloads (4) returned no matching US first-download rows. Channel
conversion is unknown. Count both surfaces separately when diagnosing
handoffs. Views can repeat and downloads can lag. Never divide across
reports to claim a visitor conversion rate or add detailed and standard
counts. These figures predate S1 and V1.

## Next comparisons

- Compare the stronger S1 order against Combat (combat, Rogue, Fox).
  Pair each plain order with its matching Copy page to test captions and
  framing together. Wolf with Ranger and Blood Countess first are separate
  lineup tests.
- Test Feature Reel, Wizard and Frost Whelp, Blood Countess and Blight
  Treant separately against a concurrent screenshot control. All five
  preview pages share Control's screenshots and promotional text. Videos
  are iPhone only. Use fresh attribution tokens for each new comparison.
- Validate finalists with the next native randomized store experiment.
  Keep inconclusive outcomes open. Further comparisons are queued, not live.
