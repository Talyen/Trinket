---
type: execution-plan
status: active
created: 2026-11-15
updated: 2026-12-22
expires: 2027-01-20
---

# Trinket launch marketing

Trinket launched December 21 for iPhone and iPad with a free download
and a one-time **Full Game** unlock (US$4.99 in the U.S.). The next
organic test pairs short gameplay clips with targeted creator outreach.
Keep warm press opportunities and Apple editorial in the mix. The paid
launch tests are underway. Treat the original pilot budgets and sequencing
below as historical proposals. Use current account settings and the
owner's campaign decisions for live limits. No new spending is implied.

Agents prepare assets, research recipients, draft outreach, verify the
storefront, and report results. The owner reviews the creative and outreach
in one batch, authorizes distribution, and approves paid spend
if the evidence supports it. Group any required account or billing setup
with the relevant decision. The [standing workflow](../../AGENTS.md#workspace-and-workflow),
[shipping checklist](../Platform/Release.md#shipping), and
[verification policy](../Platform/Verification.md) govern repository and
release work.

## Launch calendar

**Monday, December 21, 2026** is the scheduled launch date in all 173
App Store storefronts. The December 20 App Store Connect check confirmed
**1.2.0 (19)** for launch. Local go-live times vary.
[Store verification and release checks](AppStoreLaunch.md#5-complete-the-app-store-launch)

| Date | Work |
| --- | --- |
| Before the owner’s trip | Assign launch and support coverage, reconcile outreach, check PixelPicked scheduling, and rehearse reporting. |
| December 21 | Pages publishes the evergreen website and press kit automatically. Verify the shipped build and purchase flow before approved outreach to verified storefronts. |
| December 21–23 | Check support and available crash data. Consider one early paid pilot after the live U.S. checks and spend approval. |
| December 28, January 4 and January 20 | Review day 7, 14 and 30 results from the December 21 launch. At the first January check, decide what warrants the next update. |

Christmas week gives press fewer ordinary workdays. Prioritize warm contacts and
give the public a date. Use Apple’s storefront timing for internal coverage.
[Storefront start times](https://developer.apple.com/help/app-store-connect/reference/pricing-and-availability/app-store-pricing-and-availability-start-times-by-country-or-region)

## Starting point

- [x] Confirm the U.S. Full Game customer price is US$4.99. The U.S.
  estimated proceeds were $3.50 per unlock at the November 15 check.
  Use actual net proceeds when judging paid performance.
  [App Store Connect](https://appstoreconnect.apple.com/apps/6811284921)
- [x] The approved English iPhone and iPad galleries and gameplay recordings
  are in `AppStoreLaunch-Nov7/` and `AppStoreLaunch-Nov8/` inside
  `Trinket-November-2026-App-Store-and-Launch-Reviews.tar.zst` in the private
  Google Drive `Trinket/Launch archives` folder. Restore the needed directories
  under `.DerivedData/Deliverables/Release/` for local editing. The approved
  localized screenshot package is under
  `.DerivedData/Deliverables/Release/InternationalPrep/` for a later update.

## Positioning and audience

Use the shared-hand sentence below for press. Follow [pitch selection](#pitch-selection) for creators. Target single-player strategy and fantasy card RPG readers. Keep outreach high-level. Describe the free download and one-time full-game unlock. Use US$4.99 for U.S. copy and verify the customer price before quoting any other storefront.

> *Trinket!* is a turn-based card RPG where your hero and companion share a hand of cards.

Italicize *Trinket!* in formatted prose, including the exclamation point. Use plain text in email subjects, paste-ready pitches, forms, metadata and credits.

Use `Trinket!` for the App Store listing name and the approved English
metadata when describing free content, offline play, iCloud sync, or the
purchase. [English store copy](../../Localization/Store/English.json) ·
[Monetization](../Product/Monetization.md)

*Pawnbarian* shipped with a free demo and a single $4.99 iOS purchase.
The developer of *Meteorfall: Krumit's Tale* reported two prominent App Store
placements at launch and $22,600 in first-week net revenue across iOS and
Android. Those results came from an established series sold upfront.
Use the examples to choose channels and position the game. Set sales
expectations from Trinket's own results. [Pawnbarian press kit](https://j4nw.com/pawnbarian/presskit) ·
[Krumit's Tale developer postmortem](https://www.gamedeveloper.com/business/ios-android-sales-deep-dive-meteorfall-krumit-s-tale-)

## Press materials

Team Alto presents facts, screenshots, video, logo and icon as distinct downloads. Pawnbarian specifies pricing per platform and explains its central mechanic in ordinary language. Trinket follows those examples with individual downloads and a full offline bundle. Once the U.S. listing opens to new players, update the press page, its share description and the fact sheet with the live store link and release wording. Verify both newly packaged ZIPs before distributing the launch pitch. Reserve a scannable end card for situations where the audience is watching a separate screen, such as an event booth. [Alto’s Odyssey press kit](https://altosodyssey.com/press/) · [Pawnbarian press kit](https://j4nw.com/pawnbarian/presskit) · [Apple promotion tools](https://developer.apple.com/app-store/promote/)

To rebuild on this Mac, restore `LaunchMarketing-Nov17/` from `Trinket-LaunchMarketing-Nov17.tar.zst` in the private Google Drive launch archives, then run `python3 Scripts/PressKit/build.py <LaunchMarketing-Nov17> <fresh-output-directory>`. It renders the cleaned Ranger and Fox end card and packages the 2336 × 1752 transparent logo. Pass `--branded-trailers <folder>` to reuse the approved render from `Scripts/PressKit/brand.py`. It uses the “Coming to iOS” reel from `channel-edits/countess-press-2026-12-21/` and shares the curated screenshots and copy under `Website/press` with the public edition. The developer cleared the Countess soundtrack for press use on November 19. Add a live store URL only after verifying it opens the product page.

### Pitch selection

Include three separate links in every press and creator pitch, including
direct messages. Lead with a narrated trailer, then link the
[press kit](https://trinketrpg.com/press/) and [website](https://trinketrpg.com/).
For press, put the press kit on a standalone line and name the assets.
For release lists, include the platform and date near the opener.

For creators, use a natural subject that names Trinket! and fits their
series. Introduce it as an offline fantasy RPG for iPhone and iPad. Explain
why their viewers might like it, then describe a moment they can see in
the [29-second narrated trailer](https://trinketrpg.com/press/video/Trinket-short-trailer.mp4).
Use that link or the [full trailer](https://trinketrpg.com/press/video/Trinket-feature-reel.mp4)
with sound. Put the creator-tagged App Store link with the free offer.
Leave silent assets in the kit. Skip unexplained mechanics, including
Contracts, and keep screen layout out of the subject. Each pitch should
stand on its own without a request to arrange access.
[Muck Rack’s media pitching guide](https://muckrack.com/resources/guides/media-pitching)

For future copy reviews, ask independent readers to name the genre and describe a decision the player makes after reading just the opening. Then compare which accurate opening they remember. Use the outreach tracker for results. This small, targeted batch gives evidence about individual placements and reader interest. [Muck Rack’s 2026 journalist survey, p. 31](https://media.muckrack.com/documents/State_of_Journalism_2026_1.pdf)

## Press outreach tracker

| November 23 batch | Email dispatch | Editorial form receipts | Bounces | Editorial replies | Published coverage found |
| --- | ---: | ---: | ---: | ---: | ---: |
| First, 8:00 a.m. Pacific | 10 | 0 | 1 | 0 | 0 |
| Second, morning Pacific | 6 | 2 | 0 | 0 | 0 |
| Third, 10:44 a.m. Pacific | 5 | 0 | 0 | 0 | Pending check |
| Total | 21 | 2 | 1 | 0 | 0 found before the third batch |

The table covers the November 23 batches. Gmail also shows later sends,
an editorial acknowledgment and paid-placement replies. Before choosing
follow-ups, reconcile the private ledger at
`~/.local/share/trinket/press-outreach/2026-11-23/Tracker.txt` with later
sends, replies, form receipts and bounces. Record coverage only when there
is a published URL and date. Keep paid offers out of the editorial shortlist.
Hold the bounced SNAPP Attack route until a current editorial contact is verified.

| Checked | TestFlight group | Enrolled | Change from pre-send baseline | Link capacity | Active press build |
| --- | --- | ---: | ---: | ---: | --- |
| December 20 | Press Preview | 0 | 0 | 50 | Build 13, expires February 11, 2027 |

Read Press Preview enrollment in App Store Connect. Log each check date and
the change since the last check. The batches share an invite, so signups are
a group total. Attribute interest to an outlet only when the outlet identifies
itself. Keep enrollment, editorial replies and coverage as separate measures.

**Follow-up.** Prioritize warm editorial contacts and roundup desks with
a strong iOS strategy fit. Use the existing thread and send at most one
owner-approved unsolicited follow-up per outlet across the advance and
launch windows. Skip bounced and held routes, repeat form submissions, and
outlets that conflict with the [public announcement rules](../../AGENTS.md#scope-and-communication).
For launch outreach, verify downloads in the recipient’s storefront first.
[Journalist follow-up preferences](https://media.muckrack.com/documents/State_of_Journalism_2026_1.pdf#page=36)

## Before launch

- [x] **Agents · still press kit.** Package five approved iPhone screenshots, icon artwork,
  game facts and a public contact. The November 17 release evidence contains the
  stills ZIP, eight individually drafted pitches, the App Launch nomination draft
  and the D7/D14/D30 reporting worksheet.
- [x] **Agents · prelaunch press kit.** The [press page](https://trinketrpg.com/press/) and downloadable offline ZIP are public. It includes eight captioned stills across iPhone and iPad layouts, artwork and the full-resolution transparent Trinket! logo, a plain-text fact sheet, the Countess reel with a prelaunch ending, and silent creator footage. The launch cut with the App Store badge is separate. For interviews or review access, the kit points to the developer’s public contact.
- [x] **Agents · trailer.** Prepare one short fight clip for each of the seven bosses. Open on the first vocal passage with that boss’s theme and live lyrics. [Matchups, capture and edit plan](LaunchTrailer.md)
- [x] **Agents · Apple editorial.** Updated the submitted App Launch
  nomination on November 21 for all 173 launch storefronts. It leads with Hero
  and Companion combat, the solo developer story and the free download.
  It includes the December 21 date, current press kit and store links.
  [Apple featuring nominations](https://developer.apple.com/help/app-store-connect/manage-featuring-nominations/nominate-your-app-for-featuring/)
- [x] **Agents · prepare outreach.** Rank 8–12 writers, outlets, and creators based on
  recent coverage of comparable mobile games, audience fit, and a published
  contact route. Start with Pocket Gamer's weekly launch coverage and its
  iPhone and iPad card-battler roundup. Consider MiniReview and creators
  whose recent work shows they play similar games. For each pitch, record
  the recipient, reason for fit, personalized draft, intended send date,
  reply if received, and coverage link. Write one pitch and at most one
  follow-up per recipient. Check current community rules before including any community
  post. [Pocket Gamer contact guidance](https://www.pocketgamer.com/pages/contact-us/) ·
  [Pocket Gamer card-battler roundup](https://www.pocketgamer.com/best-games/card-battler-games-for-iphone-ipad-ios/) ·
  [MiniReview's Dawncaster coverage](https://minireview.io/deck-building/dawncaster-deckbuilding-rpg)
- [ ] **Agents · review access on request.** The Press Preview link still
  points to build 13. Build 15 is eligible for external beta submission.
  Submit it for external review if a priority reviewer requests advance play.
  Verify the attached build and remaining capacity before sharing a private
  link. After launch, prepare an authorized Full Game offer code on request
  when Apple allows generation. Record redemptions separately from paid unlocks.
  [External TestFlight](https://developer.apple.com/help/app-store-connect/test-a-beta-version/invite-external-testers)
  · [In-App Purchase offer codes](https://developer.apple.com/help/app-store-connect/manage-in-app-purchases/create-offer-codes-for-in-app-purchases)
- [x] **Owner · approve advance outreach.** Approved all three November 23
  batches. Record dispatch, delivery exceptions and coverage in the
  [press outreach tracker](#press-outreach-tracker).
- [x] **Agents · stage the launch review batch.** The private
  `Trinket-Launch-Review-Nov21/Review.md` packet in Release deliverables
  contains the first ten pitches with direct TestFlight access,
  launch-day posts, a press-page badge update, and the first-week reporting
  worksheet and collector. The launch-day press page and ZIP were built and
  checked privately for launch day. `Press-follow-up.md` has batch-specific
  Gmail searches and press reply snippets. Use the current outreach tracker
  to choose follow-ups.
- [ ] **Agents · refresh the launch rehearsal.** Update the private
  launch checker to expect build 19 and distinguish storefront propagation
  from purchase verification. Update the worksheet to record actual spend
  and extend collection to day 7, 14 and 30. Rehearse with the current
  press kit, including all seven boss tracks and both packaged downloads.
- [x] **Agents · automate the website and press switch.** The Pages
  workflow checks the U.S. storefront every 15 minutes December 21–23, with
  daily retries through January. Once Apple shows a free download with
  in-app purchases and reports version 1.2.0, one deploy switches both
  pages, share descriptions, badges, the captioned trailer, the fact sheet
  and both ZIPs. Pending or failed checks leave the previous site serving.
  The deployed status file keeps later builds on the released site state.
  Keep game-branded credit and required disclosures in approved outreach.
  [Pages workflow](../../.github/workflows/pages.yml)
- [ ] **Agents · check PixelPicked scheduling.** Check in the dashboard
  before launch whether an upcoming game can reserve a free Launch Week
  slot. If release status is required, request the earliest slot once the
  game is downloadable. Confirm the assigned window before promoting it.
  [PixelPicked Launch Week](https://pixelpicked.com/features/launch-campaign)

## Launch day and the first month

- [x] **Agents · publish the approved pre-order.** On November 21, confirmed
  iOS 1.0.0 build 14 and Full Game approval in App Store Connect, published
  for the United States, and verified the public product page shows
  “Coming Soon” and “Expected Dec 21, 2026.”
  [U.S. App Store listing](https://apps.apple.com/us/app/trinket/id6811284921)
- [x] **Agents · expand pre-order and Full Game availability.** On November 21,
  App Store Connect confirmed the December 21 pre-order and approved Full Game
  availability in the same 173 storefronts. Prices were already scheduled in
  each, and the U.S. date and build 14 were preserved. Mainland China and
  Vietnam remain out pending their required game licenses. Representative
  public pages confirmed the date and pre-order action, including the [UK](https://apps.apple.com/gb/app/trinket/id6811284921).
  [App availability](https://appstoreconnect.apple.com/apps/6811284921/distribution/pricing/availability)
- [x] **Agents · add pre-order links.** The [press kit](https://trinketrpg.com/press/)
  and advance drafts use the App Store link without a fixed country. Use the
  verified UK pre-order page for Pocket Gamer. The footage section also offers
  a 29-second narrated cut alongside the full feature reel and silent Blight
  Treant clip.
- [x] **Agents · set the approved App Store preview as the default.**
  Applied the corrected 29-second captioned preview to the English (U.S.)
  product page on November 23. The original preview test stopped on application
  and had zero recorded unique impressions in either arm at the last check.
  App Store Connect confirmed the approved video on version 1.0.0 and build
  14 in Pre-Order Ready for Sale. The public U.S. listing still showed the
  December 21 pre-order. Apple caps App Previews at 30 fps. The separate web
  press reel uses 60 fps.
  [Original preview test](https://appstoreconnect.apple.com/apps/6811284921/distribution/optimization/c3ddfdc8-90af-4e77-bd5c-73744600e89b)
  · [Apple's App Preview specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/app-preview-specifications/)
- [x] **Agents · submit the video-versus-screenshots comparison.**
  The English (U.S.) test splits eligible traffic 50/50. The original has the
  approved video and the treatment has zero previews. The ten iPhone and ten
  iPad screenshots match in both arms, including order. Optimization-only
  submission `3b5c3d7e-6681-4832-b38c-737d2a0b9ec7` entered review November
  23. The test started November 24 and was Collecting Data on November 26.
  [App preview vs screenshots](https://appstoreconnect.apple.com/apps/6811284921/distribution/optimization/096be046-6cae-414b-9c6a-4e14eb1b65a8)
- [ ] **Agents · read the randomized storefront test.** Record eligible
  unique impressions, conversions, estimated lift and confidence. Apple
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
- [ ] **Agents · public checks.** Confirm the U.S. listing, build, free
  download, iPhone and iPad galleries, support and privacy links, and
  Full Game offer. In the native store, check that the first gallery
  items show actual combat and character choice, and that the 29-second
  preview remains legible with sound off. Review representative localized
  storefronts and on-device renders before directing spend to them.
  Use the [release roster and go-live checks](AppStoreLaunch.md#5-complete-the-app-store-launch)
  for install, first battle, purchase, restore and support. Hold promotion
  for a blocked install, launch crash, purchase or restore failure, or save
  loss. Route confirmed defects to the release owner.
  [Apple product-page guidance](https://developer.apple.com/app-store/product-page/)
- [x] **Agents · stage community copy.** The private packet at
  `~/.local/share/trinket/launch-day/2026-12-21/Community-posts.txt` contains
  the December 21 social draft, a link to verified 60 fps gameplay, and a Developer
  Saturday comment for the first eligible thread after launch. The Reddit
  draft identifies the developer and discloses AI use in coding, illustrations,
  music and press trailer narration. Both drafts await owner review.
  [Current Developer Saturday example and rules](https://www.reddit.com/r/iosgaming/comments/1y1omln/megathread_developer_saturday_showcase_november/)
- [ ] **Agents · distribution.** Verify the posting rules for each selected
  community. Recheck the December Developer Saturday thread before posting.
  Verify the live pages, fact sheet, [launch trailer](LaunchTrailer.md#gameplay-feature-reel),
  `Trinket-Press-Kit.zip` and `Trinket-images.zip` after the automatic deploy.
  Confirm install, purchase and restore before approved promotion. Verify
  downloads in each storefront before sending people there. Use the staged
  organic link for each group (press, creators, community,
  or social) to pool small sources. Existing pre-order posts can continue
  to use the ordinary link. Keep links reserved for paid campaigns in the
  private register below.
- [ ] **Agents · coverage windows.** Check the December 25 Playtest Board
  newsletter for publication. The [listing](https://playtestboard.com/iphone-deckbuilder-games/trinket-6811284921/)
  is separate evidence. [PixelPicked](https://pixelpicked.com/game/QfxT1zEfOye/trinket)
  is booked December 26 at 4 PM through January 2 at 4 PM Pacific.
  Verify voting is open before sharing. Avoid duplicate submissions.
  Flag these windows alongside ads when reviewing discovery.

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
  changes or a milestone-triggered review prompt. Build 15 already uses the
  direct support URL in all nine localizations. Verify prioritized storefronts
  before distributing market-specific links or local price claims. Plan a
  second outreach beat around a meaningful update or a specific gameplay
  story creators can show.

## Paid test and budget

### Current decision

The owner confirmed U.S. production checks December 21. The December 22
morning snapshot includes TikTok, Google and Reddit spend and Apple Ads
impressions. The first Apple reports lack attributable campaign revenue.
Keep existing experiments separate from the organic test. Reconcile
completed days, campaign edits and owner purchases before assessing returns.
Defer sponsored creator buys until comparable cohorts support the price.
Consult the private December 22 launch reporting folder for the baseline,
campaign changes and measurement instructions before changing any setup.

### Store page and measurement

- [x] **Agents · verify page parity.** The U.S. English default page for
  version 1.1.0 and the custom page use the same preview, iPhone and iPad
  screenshot order, promotional text, and standard store header. The
  custom page’s first submission had alternate copy. The replacement
  matches the default and App Store Connect showed it approved and visible
  on December 1. Confirm it is selectable in Apple Ads. The separate
  randomized video-versus-screenshots test measures default-page conversion.
  If the default changes before the pilot, review parity again and record
  the change. Check both pages in the native store once available.
  [Custom page in App Store Connect](https://appstoreconnect.apple.com/apps/6811284921/distribution/productpages/eb25b38e-b7ea-4c51-8ff5-f07efcd40826)
  · [Apple custom product pages](https://developer.apple.com/app-store/custom-product-pages/)
- [x] **Agents · stage first-party links.** The private
  `~/.local/share/trinket/social-launch/2026-11-26/App-Store-Campaign-Links.md`
  holds Apple-generated links for the organic groups and each off-store
  test. A separate QA link resolved to Trinket's U.S. pre-order listing in
  Safari. The paid Reddit, Meta and TikTok drafts use their own Apple
  links. YouTube and PixelPicked links are staged in the register.
- [ ] **Agents · confirm attribution after launch.** On an iPhone, open the
  final placement preview or destination and verify the native store
  handoff. For off-store traffic, keep Apple's `pt` and `ct` parameters
  intact in the outgoing link. Platform UTMs alone do not supply Apple
  campaign attribution. Apple credits eligible first-time downloads
  within 24 hours of the campaign tap. The most recent eligible campaign
  link receives credit. Apple's campaign dashboard and custom-page
  reporting have small-sample thresholds, and detailed reports can also
  suppress rows. Mark suppressed or unavailable figures that way. A
  storefront URL does not geofence delivery.
  [Apple campaign links](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links/)
  · [Custom-page analytics](https://developer.apple.com/help/app-store-connect-analytics/acquisition/custom-product-pages/)
- [ ] **Agents · confirm purchase evidence.** After the first live purchases,
  confirm that the detailed App Store Purchases report supplies the Full
  Game item, page title or campaign, app download date, territory, pre-order
  flag, refunds, and estimated net proceeds. Distinguish pre-order fulfillment
  from new paid acquisition. Use App Store Connect proceeds and the
  platform's actual media spend for break-even. Log any promotional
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
| Off-store paid | Filter App Store Connect by the Apple campaign token for Reddit, Meta, TikTok, YouTube, or PixelPicked. Report each platform's outbound clicks separately from store downloads. | Filter detailed purchase rows by the same paid campaign token. Use separate tokens for the two TikTok tests. When variants share a token, use ad-level platform reports for creative delivery and clicks. |
| Organic referrals and store discovery | Filter tagged press, creators, community, and social separately. Use App Store Browse and available referral dimensions for untagged discovery. App Store Search can include paid and organic downloads. | Read tagged revenue by organic campaign and other revenue by available source. Keep untagged search or missing attribution in the mixed or unallocated totals. |

### Apple Ads pilot

| Stage | Proposed limit | What unlocks it |
| --- | ---: | --- |
| Editorial, press, and community launch | $0 | Approved assets and outreach |
| Apple Ads pilot | $100 | Passing early launch check, approved custom page, approved spend |
| Follow-up tests and repeats | $150 combined | Review each channel's cap. Repeat a setup after the mature pilot breaks even or better with measurable net proceeds. |
| Reserve | $500 | Repeat breaks even or better and total U.S. proceeds also lift against comparable no-ad periods |
| Initial ceiling | **$750** | A separate owner decision is required to exceed it |

- [ ] **Agents · pilot setup.** Prepare one U.S. Apple Ads Advanced
  Search Results campaign. Start with one Manage Bids ad group, Search Match
  off, and a few exact-match genre terms such as `card battler` and
  `offline card rpg`. Check close variants in Search Terms and exclude
  irrelevant queries. Hold brand, competitor and discovery groups for
  separate tests. Use `Apple Ads | US Card RPG Search` after approval.
  Keep its organic search keywords empty and its URL out of outreach.
  Verify the intended ad variation is serving and check whether the default
  ad received delivery. If the dedicated page is on hold, stop delivery
  until the intended setup is restored.
  [Apple Ads controls](https://ads.apple.com/app-store/help/apple-ads-basic/0001-compare-apple-ads-solutions) ·
  [Campaign structure](https://ads.apple.com/app-store/best-practices/campaign-structure) ·
  [Ad variations and fallback](https://ads.apple.com/app-store/help/ads/0078-manage-ad-variations)
- [ ] **Owner · authorize the pilot.** Review the bid ceiling, dates, budget,
  and source of purchase data. Confirm the posted credit balance and billing
  terms before authorizing spend. Configure a fixed end date and a daily
  budget whose product with the run length stays within the approved cap.
  For example, seven days at $14 sets a $98 scheduled campaign budget.
  Apple can spend above the daily average on an individual day, so verify
  the dates and total before activation. [Apple Ads budget rules](https://ads.apple.com/app-store/help/bids-and-budget/0016-manage-budgets)
- [ ] **Agents · measure and decide.** Record search terms, spend, taps, and
  tap-through first-time downloads in Apple Ads. Use the dedicated custom
  page and download dates in App Store Connect to measure Full Game net
  proceeds for the paid cohort. Record the first delivery check, then read
  early results at days 7 and 14. Apple Ads can credit a download up to 30
  days after the ad tap. Define the included acquisition window before
  spending and record any late downloads separately until mature. Make the
  repeat decision after the last included download has had 30 days to convert
  and reporting has caught up. Hold further spend if reporting gaps,
  suppression, or mixed traffic prevent a reliable comparison.
  [Apple Ads reporting](https://ads.apple.com/app-store/help/reporting/0023-reporting-options-and-definitions) ·
  [App Store Purchases report](https://developer.apple.com/documentation/analytics-reports/app-store-purchase)
- [ ] **Owner · repeat or stop.** Break-even is **$1.00 in Full Game net
  proceeds per $1 of ad spend**. Use mature cohorts and exclude free codes.
  A result at or above break-even qualifies for a repeat. If the margin is
  narrow or the measurable sample is small, repeat at the original cap to
  check whether it holds. Stop a setup with a measurable loss. If the
  repeat covers spend and U.S. proceeds rise against comparable no-ad periods,
  authorize reserve spend in steps. Note any featuring, coverage, or sale
  that overlaps the comparison. If the impact cannot be isolated, hold the
  reserve. Keep broader paid promotion out of the first round.

**Bid math.** At $3.50 per unlock, $100 needs 29 paid unlocks to break even.
A 5% download-to-paid rate implies about $0.18 in break-even cost per
first-time download. That conversion is illustrative. Use the measured
rate times actual net proceeds per unlock to estimate break-even cost per
download. Multiply by the observed tap-to-first-time-download rate to
estimate the break-even cost-per-tap ceiling. If the campaign delivers
little volume at that bid, record the result and retain the budget.

For a fixed-fee placement, divide the full placement cost by measured net
proceeds per unlock to estimate the required unlocks. Divide by the expected
download-to-unlock rate to estimate the required first-time downloads.
For example, a $20 placement needs about 115 downloads at $3.50 per unlock
and 5% conversion. Use observed outbound clicks and store conversion to
judge whether that volume is plausible. Include direct creative fees in
test cost and record production time separately.

### Organic creative tests

Keep the seven launch-week boss posts separate. Use the private
`~/.local/share/trinket/creator-discovery/2026-12-22/` review package
for the January clips, creator screening, drafts and results log.
The [Steam publisher's advice](https://x.com/KirillOresxma1/status/2135370129277948123)
suggests testing short videos and playable access. Judge them against
Trinket's own iOS results.

- Include mobile game discoveries, RPGs, offline recommendations and
  gameplay channels. For short-form outreach verify a portrait video,
  a public contact route and a relevant audience. Check the current
  storefront, rules and past sends across aliases. Use the [pitch links](#pitch-selection)
  and tailor the introduction to the series. Skip paid placements.
  Record delivery notices and replies separately from published features.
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

### Advertiser credits

Before approving a campaign, check its account's Billing or Promotions
screen. Record the amount actually posted, eligible campaign types,
qualifying cash spend, enrollment and earn-by dates, use-by date, and any
taxes or fees. Favor credits already available and spend-to-earn offers
whose requirements fit an independently justified test. Qualified credits
can pay for a follow-up within its approved media cap. Keep campaigns on
fixed stop dates and check delivery near credit exhaustion. Account for
credits during campaign budgeting after the go-live checks. Let offers lapse
when their minimum spend or deadline exceeds the approved pilot.

| Channel | Offer and account state checked November 26, 2026 | How to use it |
| --- | --- | --- |
| Apple Ads | Apple offers eligible linked developer accounts an automatic one-time **$100** credit, with no matching spend threshold. Trinket Billing shows a promo credit applied November 26 and a saved payment method. [Apple promo credit](https://ads.apple.com/app-store/help/billing/0032-apple-ads-promo-credit) | Give the first pilot priority once the store and dedicated page pass their checks. Confirm the remaining balance and any non-credit charges. Set the gross media cap within the balance if planning a credit-funded pilot. |
| Google Ads / YouTube | Trinket has a redeemed **spend $500, get $500** offer. Spend must qualify by **January 25, 2027**. The credit has yet to be granted, and the account says it expires 60 days after it is earned. The account has a saved primary card. [Google promotion rules](https://support.google.com/google-ads/answer/16915411?hl=en) | Keep the $20 YouTube pilot as proposed. Consider the offer only if results independently justify a separately approved $500 test that can finish before the deadline. The credit covers later delivery once posted. |
| Reddit | The offer is already applied to the account. It shows **$500 credit after $500 spend**, **valid through December 11, 2026**, and $0 progress. The account has no saved card. [Reddit offer](https://www.business.reddit.com/marketing/ad-credit-offer) | Let this offer lapse under the December 21 release plan. Check for a new self-serve offer at launch and keep the $25 pilot cap. |
| Facebook and Instagram | No credit or payment method was visible in Trinket's Meta billing settings. Account-specific offers may surface separately. | Recheck the account before spending and apply any verified offer that fits the $25 test. |
| TikTok | The account showed zero available promotions and requires billing setup. TikTok publishes account-specific tiers, including an eligible signup offer at **$200 spend for $200 credit**. The account still showed the inactive agreement banner. [TikTok signup offers](https://ads.tiktok.com/affiliate/university/tiktok-ads-coupon-signup-offers?language=en) | Keep it on hold until the self-serve blockers clear. Use the account's actual offer if a claimable promotion fits the intended test. |
| PixelPicked | Spotlight is **$29 for one week**. The public site offers **four weeks for the price of three ($87)** and says delivery continues free until the promised impression count is reached. The signed-in account and any saved card were unavailable for verification. [PixelPicked pricing](https://pixelpicked.com/pricing) | Buy one week only after approval. Record the actual delivery window for comparison, including any unpaid extension. Consider the bundle after measurable payback supports a repeat. |
| AppLovin | No public new-advertiser credit for AppDiscovery was verified. The channel remains deferred under the measurement and volume requirements below. | Check only if the channel later qualifies on its own merits. |

Record gross media spend, credit actually applied, and cash charged,
including fees and taxes where relevant. Use **net Full Game proceeds
minus cash charged** for the cash result. Use **net Full Game proceeds
divided by gross media spend** for the repeat decision. If a credit covers
the full charge, report the cash result in dollars. Record any pending
credit separately until it posts.

### Off-store pilots

Use the early launch check to decide when an off-store pilot can begin.
Draw these tests from the follow-up pool. Run one channel at a time,
with one U.S. iOS audience and one destination link per pilot where the
platform supports it. Hold the creative and targeting steady for each run.
With a tiny cap, the two approved clips are staged options. Pick one for
the first spend, and use the other for a follow-up only if there is enough
volume to compare. Check for automatic creative additions, audio changes,
and placement expansion that would change the test. View or link-click
optimization can diagnose delivery and traffic costs. Use Apple installs
and Full Game net proceeds to judge payback. Check the iPhone render, safe
areas, captions, the download badge, applicable AI disclosures, and paid-use
rights for the soundtrack and narration before approval. Recheck the
duration, renewal terms, and accepted cap before any purchase or activation.
Keep any campaign with an unmet gate on hold.
[TikTok advertiser disclosure guidance](https://ads.tiktok.com/business/library/AI_Safety_Essentials_for_TikTok_Advertisers.pdf)
· [Reddit asset disclosures](https://business.reddithelp.com/s/article/ai-transparency)

| Test | Proposed cap | Staged setup and decision before spend |
| --- | ---: | --- |
| PixelPicked | $29 for one week | Keep the existing listing as a baseline. Confirm self-serve checkout, exact placement, reporting and that the purchase covers a single Spotlight week. Allow for an unpaid extension if delivery misses the impression guarantee. Use the paid link if it accepts a separate destination. If it shares the existing link, use one stable listing token across matched unpaid and paid periods and log any editorial feature. [PixelPicked visibility](https://pixelpicked.com/features/mobile-game-visibility) |
| Reddit | $25 total | Standard Traffic, U.S. iOS and the r/iosgaming audience, with expansion off. Community targeting follows those users across Reddit. This single community is a narrow fit check. Consider more relevant communities in a later run if delivery is too small. Check the 3:4 feed crop and room for daily overdelivery. The current editor has both tagged ads. Rebuild from the private `Reddit-Campaign-Recovery.md` if the Safari draft is lost. [Reddit audiences](https://business.reddithelp.com/s/article/reddit-audiences) · [Campaign setup](https://business.reddithelp.com/articles/Knowledge/Set-up-a-Reddit-Ads-Campaign) |
| YouTube | $20 total | After advertiser verification and billing checks, assess a tagged YouTube Shorts-only Demand Gen traffic test with iOS phones/tablets. Verify the subtype offers the required destination, targeting, accepted cost controls and reporting in this account. If it does not fit the cap, hold it. [Channel controls](https://support.google.com/google-ads/answer/15973205?hl=en) · [Device and campaign setup](https://support.google.com/google-ads/answer/13695389?hl=en) |
| Facebook and Instagram | $25 total | Both tagged Traffic ads are in draft. Start with Facebook and Instagram iOS placements and read delivery by placement. The saved ad set uses landing page views. Check that the chosen goal registers usable traffic to the App Store, and read outbound clicks alongside Apple results. [Meta Traffic](https://business-auth.facebook.com/business/ads/ad-objectives/traffic) |
| TikTok | $280 total testing ceiling | Start with two separate $60 lifetime tests and hold $160 for follow-ups. The unpublished U.S. iOS Traffic draft contains both new-logo clips. Stage one clip per ad group with its own Apple campaign link, and verify billing, eligible placements, and the lifetime cap before each test. [TikTok test sequence](#tiktok-test-sequence) |
| AppLovin | Hold | In-game inventory can reach players at scale. AppLovin requires a mobile measurement partner and recommends at least 15–20 events a day across the campaign for stable optimization. Revisit after measured proceeds per download and a budget that can support the intended event. [Required measurement](https://support.applovin.com/en/growth/promoting-your-apps/track-and-optimize/set-up-mmp-tracking) · [Volume guidance](https://support.applovin.com/en/growth/promoting-your-apps/track-and-optimize/scale-your-campaign) |

Use Apple's first-party reporting for these pilots. Revisit privacy-preserving
app promotion measurement when there is a specific optimization event,
enough expected volume, and a supported SDK or measurement partner worth
maintaining. Review privacy disclosures and tracking rules before any
integration. Reddit App Promotion requires a supported measurement
partner, and Google Ads can import in-app events from Firebase or a partner.
[Apple AdAttributionKit](https://developer.apple.com/app-store/ad-attribution/)
· [Reddit App Promotion](https://business.reddithelp.com/articles/Knowledge/app-install-ads)
· [Google mobile conversion tracking](https://support.google.com/google-ads/answer/16056245?hl=en)

Estimate additional sales before scaling by cross-checking comparable
no-spend weekdays, keeping major creative or listing changes out of the
window, and logging simultaneous press, featuring, and release effects.
Record ratings and reviews as separate outcomes. Use the same **$1 in net
Full Game proceeds per $1 spent** threshold across platforms.

#### TikTok test sequence

Start after the live U.S. listing, Full Game purchase and restore, and
App Store attribution pass the early launch checks. Confirm that account
billing and any agreement requirements are clear. Get approval for each
run before activating it.

1. Run **Wizard and Frost Whelp** alone for three days with a **$60
   ad-group lifetime cap**. Keep the second ad group off.
2. Run **The Blood Countess** alone in a comparable three-day window
   with its own **$60 ad-group lifetime cap**. Keep U.S. iOS targeting,
   placements, ad copy, and the App Store product page the same. Keep
   automatic creative additions and video changes off. Record launch,
   press, or featuring differences that could affect either window.
3. Compare cost per outbound click, attributed first-time downloads, and
   Full Game net proceeds as they mature. Give each clip its own Apple
   campaign token and verify both links in the native store. Treat small
   samples as directional and record suppressed metrics as unavailable.
   Review the results before approving any of the **$160** held for
   follow-ups. Count the first $120 against the shared $150 follow-up pool.
   Any further spend must fit the remaining shared pool or the approved
   reserve, within the $750 overall launch ceiling.
   [Apple campaign links](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links/)

TikTok calculates the ad-group lifetime minimum from $20 per scheduled
day and can spend unevenly within a window. Verify the $60 cap and exact
start and end times for both three-day ad groups in Ads Manager. The
current draft uses a $20 daily budget and keeps both clips in one ad.
Set up the separate capped ad groups before publishing. Keep delivery
off if the account does not accept the planned cap.
[TikTok lifetime budgets](https://ads.tiktok.com/resources/help/article/about-lifetime-budgets?lang=en-GB)
· [TikTok placements](https://ads.tiktok.com/resources/help/article/eligible-placements)

## Progress and handoff

Update this table when a decision, asset, or meaningful result changes.
Keep exports, clips, and review bundles under
`.DerivedData/Deliverables/Release/`. Record dates and aggregate results
here. Keep access codes, credentials, and private recipient details out of Git.

| Milestone | Status | Date or evidence |
| --- | --- | --- |
| Release state and source assets checked | Complete | November 15, 2026 |
| Stills, copy, eight pitches, nomination and reporting worksheet | Drafts prepared | Nov 17, retained Release evidence folder `LaunchMarketing-Nov17` |
| Trailer | Narrated feature reel cleared for press | Nov 19, Wizard and Frost Whelp face the Blood Countess. The cut includes three Homestead buildings, Bear recruitment, a skill and an ultimate, two Contract rewards, and a Desert Voyage. The revised 93-second master carries the Countess’s song across the end card. Prelaunch kit includes English captions. [Script and review master](LaunchTrailer.md#gameplay-feature-reel) |
| Prelaunch press kit | Public and checked on iPhone | Nov 19, retained Release folder `Trinket-Ambush-Launch/Press`. A full ZIP and an image-only ZIP accompany the press page. The public edition is live on [the press page](https://trinketrpg.com/press/) with silent creator footage, seven screenshots, original artwork, a fact sheet and offline downloads. The narrated trailer played in Safari on the iPhone 14 Pro. Anonymous requests retrieved all 26 linked assets. The downloaded press ZIP (27 entries) and image ZIP (11 entries) passed integrity checks. The developer cleared the Blood Countess soundtrack for press publication, download and editorial use. The full edition adds the 93-second narrated trailer and English captions. |
| Reporting access | Ongoing analytics enabled Nov 19 | Apple accepted the request. The download and purchase report catalogs are readable. Both had zero delivered instances before launch. Sales and Trends accepted the vendor number and returned its no-sales response for November 12 and 17. Verify the first delivered report after sales begin. The first-month reporting rehearsal is `LaunchReadiness-Nov19/Reporting.md` in the private Google Drive November App Store and launch reviews archive. |
| Global launch date | Confirmed by owner | December 21, 2026 in the U.S. and 172 eligible additional storefronts. The prelaunch film and press fact sheet carry the date. |
| Launch candidate and pre-order | Build 19 verified December 20 | App Store Connect confirmed 1.2.0 (19) and 173 scheduled storefronts. [Release evidence and live checks](AppStoreLaunch.md#5-complete-the-app-store-launch) |
| Press access | Build 13 attached December 1 | Fifty slots, zero enrolled, expires February 11, 2027. Build 15 is eligible for external beta submission if a priority reviewer requests advance access. |
| Featuring nomination | Submitted November 19, updated November 21 | Apple confirmed nomination `9a7f1d2d-b137-40ca-af15-432c455ae3ab` stayed submitted with the December 21 date, 173 storefronts, a gameplay-led pitch, the press kit, trailer, still and App Store link. |
| First-week reporting | Early reports available | December 22 snapshot covers December 20–21. Separate preorders and the owner purchase. Review again December 28. |
| Editorial review | Shared-hand opener selected | The preceding editorial drafts are in the retained Release folder `LaunchPitch-Nov20/`. The press page and offline downloads share one set of captions and release facts. The owner accepted the existing trailer. The second editorial pass covers press copy, outreach and image assets. |
| Press outreach | Initial batches and later pitches sent | Reconcile later Gmail sends and replies in the [press outreach tracker](#press-outreach-tracker) before choosing follow-ups. |
| Launch-day rehearsal | Refresh pending | The automated Pages deploy packages both site states. Refresh the private launch checker and first-month reporting rehearsal. |
| Verified public launch | U.S. verified | December 21 production checks. U.S. lookup returned 1.2.1 December 22. Recheck local offers before pitching. |
| Day 7, 14, and 30 sales and conversion snapshots | Pending | |
| Paid pilot decision and result | In progress | |
| Repeat and reserve decisions | Pending | |
| Localized gallery and polish decision | January review | Approved gallery is staged. Prioritize against live player feedback and conversion. |

For each checkpoint, record the reporting window, source, first-time
downloads, paid unlocks, refunds, net proceeds, spend, and decision.
Record the reason when a stage is skipped. At closeout, link the final
launch and spending decisions in the handoff and retire this plan under
the [plan lifecycle](README.md).
