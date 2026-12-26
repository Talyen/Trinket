---
type: execution-plan
status: active
created: 2026-11-15
updated: 2026-12-26
expires: 2027-01-20
---

# Trinket launch marketing

Trinket! launched December 21, 2026 on iPhone and iPad. The first three
chapters are free. Full Game is a single purchase (US$4.99 in the U.S.).
Verify local pricing and availability before quoting them. The U.S.
lookup showed 1.2.1 on December 22. That lookup cannot verify purchases.

## Marketing handoff

Dec 26, 2026 Pacific. Use $1 per first download as a reference only.
Compare net proceeds and cost per first download at the same cohort age.
Run `python3 Attribution/measurement.py` before spending. Verify the
[measurement route](../../Attribution/README.md#before-spending) first.
No tracking prompt or analytics setting. Never treat missing as zero.

- Store: 1.2.3 live. 1.2.4 and nine pages waiting. Preserve the trailer comparison.
- Apple Ads: A21B Mexico exact, $0.15 tap ceiling. Require New Downloads.
- Reddit: R4 off. R26 Mexico and R27 Brazil have separate tags. No expansion on clicks.
- Google: G2 and G8 off. Compare V2 and V3 within pairs after Dec 27 and reporting lag.
- Meta: M9 paused before confirmed delivery. Keep native tests off without isolated results.
- TikTok: T6 ended. Mapping changed Dec 26. Allow 72 hours before app advertising.
- Outreach: email first. Check private send and code records before any pitch.

## Working from evidence

Replace the handoff above when decisions change. Keep detailed numbers in
their owning plan. Start a fresh chat for a new workstream if useful.
Run `python3 Scripts/marketing.py T6` for matching paragraphs or add
`--report 2026-12-25` with a tag like `reddit` for cached US arrivals.
Use the printed file and line for more detail. Check export freshness,
market and attribution window before drawing conclusions.

In Safari, reuse the selected app and tab. Group related reads in one
call. Filter the accessibility text locally to relevant rows with headers,
dates and units. Keep full results local and report only changes on
rechecks. Wait for meaningful state changes. Inspect each distinct layout
visually, including surrounding UI for cropping. Reuse verified previews
for identical layouts. Never skip checking the destination, device, budget
or final saved state to save context.

## Work by topic

| Work | Where to start |
| --- | --- |
| Release, support, purchase and restore | [App Store launch checks](AppStoreLaunch.md#5-complete-the-app-store-launch) |
| Creator screening, pitch links, press history and follow-ups | [Outreach](LaunchOutreach.md) |
| Delivery, credits, attribution and repeat decisions | [Ads and measurement](LaunchAds.md) |
| Paid install campaigns and attribution setup | [Install campaigns](InstallCampaigns.md) |
| Full Game purchase funnel | [Purchase funnel](PurchaseFunnel.md) |
| Storefront metadata and conversion tests | [Store conversion](StoreConversion.md) |
| Video masters, lyrics, capture and exports | [Trailer production](LaunchTrailer.md) |
| Social publication, storefront tests and reporting | [First month](#launch-day-and-the-first-month) |

Follow the [standing workflow](../../AGENTS.md#workspace-and-workflow) and
[verification policy](../Platform/Verification.md). Keep recipient details,
review links, codes and raw reports private. Confirm approval for each new
distribution or spending decision. Existing tests confer no additional budget.

## Launch calendar

Dates are Pacific. Record actual publication and delivery alongside each
review so that overlapping campaigns remain visible.

| Date | Check |
| --- | --- |
| December 21–23 | Reconcile production evidence and support coverage. Check install, purchase, restore, saves and crashes. |
| December 23–29 | Verify scheduled videos as they go live. Compare posts at equal ages. |
| December 25 | Check the Playtest Board newsletter separately from its [listing](https://playtestboard.com/iphone-deckbuilder-games/trinket-6811284921/). |
| December 26 at 4 pm to January 2 at 4 pm | [PixelPicked](https://pixelpicked.com/game/QfxT1zEfOye/trinket) is booked. Confirm voting is open before sharing. Avoid resubmission. |
| December 28, January 4 and January 20 | Review days 7, 14 and 30. Use the January readouts for update and acquisition decisions. |

## Press materials

Check the [website](https://trinketrpg.com/), [press kit](https://trinketrpg.com/press/),
fact sheet, captioned [trailer](LaunchTrailer.md#gameplay-feature-reel),
`Trinket-Press-Kit.zip` and `Trinket-images.zip` after changes. Verify live
store links and release wording in the downloads as well as on the page.
The [Pages workflow](../../.github/workflows/pages.yml) manages the website
and press switch together. Check deployed status before any manual action.

For a press kit rebuild, restore `LaunchMarketing-Nov17/` from the private Google Drive
launch archives (`Trinket-LaunchMarketing-Nov17.tar.zst`). Use
`python3 Scripts/PressKit/build.py <LaunchMarketing-Nov17> <fresh-output-directory>`
and check the selected release state. Use `--branded-trailers <folder>` for
approved renders. Check for obsolete pre-order end cards. The developer cleared
the Countess soundtrack for press use November 19. Verify rights for other cuts.
Use the [English listing](../../Localization/Store/English.json) and
[monetization policy](../Product/Monetization.md) for claims.

For the approved English galleries and gameplay recordings, restore
`AppStoreLaunch-Nov7/` and `AppStoreLaunch-Nov8/` from
`Trinket-November-2026-App-Store-and-Launch-Reviews.tar.zst` in the same
archive folder. Confirm the current listing before reusing older screenshots.

## Launch day and the first month

### Organic discovery, Dec 25

- [Guide](https://trinketrpg.com/guide/) and localized homepages use
  `trinket-guide` on direct App Store links. English homepage and press
  buttons retain `trinket-site`. These are surface tags, not proof of a
  Google referral. Keep tagged first downloads separate from Apple Search.
- Check [sitemap](https://trinketrpg.com/sitemap.xml) discovery, indexed
  pages, non-brand queries and clicks by country after indexing. Compare
  equal windows. Measure homepage and guide paths separately. Verify
  redirects, language alternates and the app link after release changes.
- For new press contacts follow [review access](LaunchOutreach.md#review-access-and-community-posts).

### Discovery decisions and release gates

See [store conversion](StoreConversion.md) for the page queue. No scheduled changes.

- **Search now.** Published only `turn based` on the approved en-US
  [Shared hand page](https://apps.apple.com/us/app/trinket/id6811284921?ppid=58515726-afbe-4226-a8c6-d54d8d88fd23).
  The retired TikTok traffic destination leads with Knight and Bear,
  Countess and Living Armor. Reserve it for search. Its internal name
  does not imply TikTok attribution. Verify page ID and heading together.
  Meta Gameplay briefly had `companions` selected around 7:14 pm Pacific.
  Removed and verified on reload. Flag Dec 26 UTC as a transition day.
  Never infer an organic download from page totals alone.
- **Page approval.** Six drafts requeued per [Store Conversion](StoreConversion.md). Preserve S1, V1 and the
  four paid trailer arms. After matched reads, consider Fox for
  companions, Rogue for heroes and Combat for strategy. Use only
  [approved localized keywords](https://developer.apple.com/help/app-store-connect/create-custom-product-pages/configure-multiple-product-page-versions/).
  Do not reuse the same combination across pages.
- **1.2.3 live.** Preserve ratings. Compare storefront rating counts
  at release, +7, +14 and +30 days against private `ratings-1916.csv`
  (Dec 25 Pacific). US 4 at 5.0, BR 1 at 4.0, no ratings returned for
  CA, GB, AU, DE, ES, FR, JP, KR, MX or TW. Brazilian VoiceOver review
  already answered. Verify Chapter 1 request after rewards dismiss.
  StoreKit controls display. Ratings per 100 app units are directional,
  since existing players may also rate. Track US 25/50/100 milestones.
- **1.2.4.** Follow [localized storefronts](StoreConversion.md#localized-storefronts).
  Recheck assignments as turn-based moves into the subtitle. Consider
  combat or tactics on a combat page and pets on Fox. Compare on equal
  storefront windows and preserve best-performing translations.
- **Next content release.** Adapt the nomination below with a confirmed
  feature, date, playable path and existing trailer at least two weeks
  ahead. Consider an In-App Event only for a real time-limited activity.
- **Product investigation.** No GameKit integration found (note: locked decision
  [PD-009](../Product/Decisions.md) and [Identity](../Product/Identity.md) currently
  prohibit Game Center integration, so explicit product approval is required to
  reopen PD-009 before scoping or building). First scope
  an optional [Game Center challenge](https://developer.apple.com/help/app-store-connect/configure-game-center/manage-challenges/)
  on a single leaderboard. Prefer a fixed free Spire encounter with
  identical parties and gear, fewest turns to victory. Test repeatability,
  ties, interrupted runs, offline play and declined sign-in before
  considering weekly rotations. Keep the normal campaign independent.
- **Full Game purchase.** Apple lists no promoted purchase. FullGameStorefront
  processes transaction deliveries but lacks [external purchase intents](https://developer.apple.com/documentation/storekit/purchaseintent/intents).
  Before promotion, handle the single product, reuse verified fulfillment
  and test cold start, already owned, pending, cancellation and restore
  in sandbox. Review both product proposals before implementation.

### Measuring additional downloads

Use [discovery.py](../../Attribution/discovery.py) with private
[Apple exports](../../Attribution/README.md). Keep raw files outside Git.
Run `python3 Attribution/discovery.py "$EXPORT" > "$EXPORT/discovery.csv"`.
Standard UTC Search and Browse can contain paid activity. Track impressions,
views and first downloads separately. Never subtract network claims.
Dec 21–24 UTC US search showed 3,170 impressions, 207 views and 22
reported first downloads excluding preorders. Launch and holidays overlap.

- Once storefronts are stable, select two territories with similar levels
  and trends for seven full Pacific days. Preselect test and control.
  Skip if sparse, trending apart or affected by releases or features.
  Keep other spend steady. Add one iOS install experiment up to $25 in
  the test territory for seven days. Record actual additional USD spend.
  Return to baseline for 14 days. Keep weekly snapshots for all 28 days.
- Run `python3 Attribution/discovery.py "$EXPORT" --history "$W1" "$W2" "$W3" --lift "$START_PT" "$TEST" "$CONTROL" "$USD"`
  using the first test date (YYYY-MM-DD) and two-letter territories.
  The estimate subtracts the control's change from the test's change
  in Pacific app units. Check both follow-up weeks for persistence.
  Small differences within normal fluctuations are inconclusive.
  Repeat a credible sub-$2 result before scaling. Never assume a fixed
  organic multiplier or combine Analytics first downloads with sales.

### Website acquisition, Dec 25

Home and press request a [Safari Smart App Banner](https://developer.apple.com/documentation/webkit/promoting-apps-with-smart-app-banners)
on eligible devices. Verify display separately on iPhone. The three store
buttons share [campaign link](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links)
`trinket-site` to pool low traffic. Apple requires at least five first
downloads for reporting. Do not assign banner opens to this button tag
or interpret an absent row as zero.

### Discovery follow-up, Dec 25

Mobile Game Report confirmed the free editorial submission in queue,
tag trinket-mgr. No email or developer name supplied. Check the site
before following up. PlayTestBoard listing exists, newsletter unconfirmed.
Confirmed the Dec 25 Iron Bear [Instagram Reel](https://www.instagram.com/trinketrpg/reel/DhYvVR8u4lQ/),
[TikTok post](https://www.tiktok.com/@trinketrpg/video/7722229204321963295)
and [YouTube Short](https://youtube.com/shorts/UPAFSHNE2b0) at their public
URLs. Facebook publication unconfirmed.
AppRaven had 52 views Nov 23–24 and 21 first downloads Dec 20–21 UTC
on one view. Another eight first downloads came Dec 22–23, none Dec 24–25.
Preorders may explain the timing. Two purchase events are separate.
No verified collection or Dec 26 public Hot Games or recent review match.
The giveaway inquiry was sent Dec 25 Pacific. Avoid duplicate contact.
[AppsHunter](https://appshunter.io/ios/app/trinket/id6811284921) already
lists Trinket. Check for fresh metadata and referral traffic after 1.2.4. Avoid repeating the launch
posts in r/playmygame and r/IndieGame. For r/MobileGaming, read the
current promotional thread rules first. No new community posts sent.

[Apple featuring](https://developer.apple.com/app-store/getting-featured/)
draft for a future player-facing update, at least two weeks ahead.
Tie it to a confirmed new feature and date before filing. Do not claim
new content for an attribution update.

> In Trinket!, a hero and a companion share a single hand. Pair a Rogue
> with a fox, then bring a dragon to the same fight and see how your
> options change. Play one-handed offline on iPhone or on iPad. The first
> three chapters are free, with a one-time unlock and no advertising.
> Illustrations include AI-assisted artwork.

### Organic video

The platforms accepted seven native schedules each for December 23–29 on
Instagram, Facebook, TikTok and YouTube. YouTube uses the short trailer on
December 26 in place of the Treant clip. Four Story frames were published
on each Meta account December 22. Instagram groups them under Your Party
and Bosses. The companion carousel is pinned.

Use `~/.local/share/trinket/creator-discovery/2026-12-22/Social/Week/`.
Check `Status.csv` against native queues before publishing anything again.
`Plan.md` lists times. Record observations in `Metrics.csv`. Keep desktop
automation paused. Use native scheduling or publish approved content directly
where scheduling is unavailable. Keep proposed January edits separate.

- Rotate shared-hand decisions, the free offer and boss encounters on
  Shorts, Reels and TikTok where eligible. Keep the full frame, lyrics,
  original sound and store ending. Compare within each platform at the
  same age. Recheck the strongest hook using the same clip with only the
  caption changed. Log qualified clicks, first downloads, unlocks and
  proceeds. Pooled creator and organic tags support group comparisons only.
- At the December 28, January 4 and January 20 reviews, check available
  retention and [opt-in sessions](https://developer.apple.com/documentation/analytics-reports/app-sessions).
  Divide total seconds by sessions for the mean. Aggregates cannot establish
  median playtime or chapter progression. Ask where players stopped, what
  they expected next and whether they understood the unlock. Investigate
  repeated friction before scaling. Keep suppressed data unknown.
- Use actual search terms and localized gallery results to choose the
  next message or storefront. Measure any future In-App Event separately.


### Store experiments

Track [paid screenshot and trailer comparisons](StoreConversion.md) separately
from the randomized default-page test below.

- [x] **Agents · submit the video-versus-screenshots comparison.**
  The English (U.S.) test splits eligible traffic 50/50. The original has the
  approved video and the treatment has zero previews. The ten iPhone and ten
  iPad screenshots match in both arms, including order. Optimization-only
  submission `3b5c3d7e-6681-4832-b38c-737d2a0b9ec7` entered review November
  23. The test started November 24 and was Collecting Data on November 26.
  [App preview vs screenshots](https://appstoreconnect.apple.com/apps/6811284921/distribution/optimization/096be046-6cae-414b-9c6a-4e14eb1b65a8)
- [x] **Dec 26 Pacific.** Still running after 1.2.3. Original
  trailer 931 unique impressions at 1.10% conversion, screenshots 911 at
  1.92%. Apple reports +74.46% improvement but only 6.1% confidence.
  Keep collecting. Do not derive exact downloads from modeled percentages. Apple
  includes pre-orders in its conversion metric. Log the December 1 switch to build 15, the later update to
  build 19 and the change from pre-orders to live downloads. Compare the
  periods separately where data permits. Keep the underlying assets stable.
  Wait for at least 90% confidence and a meaningful lift before applying a winner. A test that
  collects too little data can end inconclusive. Product Page Optimization
  assigns eligible visitors at random on the default page. A dedicated
  custom page for a paid campaign does not enter this test.
  [Apple test analytics](https://developer.apple.com/help/app-store-connect-analytics/acquisition/product-page-optimization/)
  · [Apple test scope](https://developer.apple.com/help/app-store-connect/create-product-page-optimization-tests/overview-of-product-page-optimization/)
- [x] **Agents · submit the three selected product page headers.** On November
  21, App Store Connect validated all three as header-only PNGs. Standalone
  asset submission `a54e83a5-e5b7-4249-bf48-6058c5dc4531` is complete.
  Apple approved all three assets.
  [App Store Connect Asset Library](https://appstoreconnect.apple.com/apps/6811284921/distribution/asset-library)
- [ ] **Agents · revisit the approved header test in January.** Wait for
  the preview test to conclude and review whether live traffic can support
  a second test. The approved options are **01 Forest Ambush (Existing game
  artwork)**, **03 Into the Forge (Sunburst)** and **01 Forest Ambush (Sunburst)**.
  Hold the preview, screenshots and search-result artwork steady if the
  header test goes ahead.
  [Apple’s test setup](https://developer.apple.com/help/app-store-connect/create-product-page-optimization-tests/create-a-test)

### Reporting and product decisions

The December 22 baseline covers December 20–21. Sales and Trends showed
111 first downloads and nine unlocks across all sources. Analytics reported
107 first downloads including 80 pre-orders. Preserve each source and
processing date separately. Reconcile the owner purchase before using net
results. The [ads plan](LaunchAds.md) identifies the private reporting files.

- [ ] **Agents · pre-spend snapshot and follow-up.** Record the available
  pre-spend store data and the exact time of first paid delivery. If the
  first snapshot is short or reports are still catching up, record the
  gap and backfill it when data arrives. On launch days 7, 14, and 30, pull
  App Store impressions, product page views, first-time downloads,
  download-to-paid cohorts, Full Game purchases and net proceeds, refunds,
  and material support issues. Record pre-order fulfillment separately
  within first-time downloads. Mark any reporting day that contains both
  pre-spend and paid activity. Use Sales and Trends to cross-check
  aggregate Full Game sales. Include U.S. and international totals and the
  strongest storefronts in each snapshot, with reporting dates, cohort age,
  and lag. Read cohorts at the same age when comparing channels.
  [Apple cohort reporting](https://developer.apple.com/help/app-store-connect-analytics/monetization/cohorts/) ·
  [Analytics Reports API](https://developer.apple.com/help/app-store-connect-analytics/overview/analytics-reports-api)
- [ ] **Agents · respond to the funnel.** If qualified reach is low, revise
  the pitch or recipient list. If views are healthy and downloads lag,
  review the lead screenshot and store message. If people download but
  rarely buy after the cohort matures, inspect the free-to-paid path and
  actual player feedback before proposing a product change. Escalate
  confirmed purchase, restore, or save problems as soon as they are found.
- [ ] **Agents · January update decision.** Keep the approved localized
  galleries staged. Use the first January readout and player reports to
  decide whether the next update needs localized screenshots, store copy
  changes or a milestone-triggered review prompt. Check the direct support URL
  in all nine localizations and verify prioritized storefronts
  before distributing market-specific links or local price claims. Plan a
  second outreach beat around a meaningful update or a specific gameplay
  story creators can show.
- [ ] Update the private collector for the shipped version and actual spend.
  Verify the worksheet handles delayed reports and all three checkpoints.
  Record unresolved gaps, decisions and the next review date. At closeout,
  follow the [plan lifecycle](README.md).
