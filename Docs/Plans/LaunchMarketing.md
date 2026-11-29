---
type: execution-plan
status: active
created: 2026-11-15
updated: 2026-11-28
expires: 2026-11-30
---

# Trinket launch marketing

Launch Trinket for iPhone and iPad in 173 App Store storefronts with a free
download and a one-time **Full Game** unlock (US$4.99 in the U.S.). Lead with
Apple editorial and targeted mobile game coverage. Start one capped paid
pilot shortly after launch when the storefront, purchase flow, attribution
setup, and spend approval are in place.

Agents prepare assets, research recipients, draft outreach, verify the
storefront, and report results. The owner reviews the creative and outreach
in one batch, authorizes pre-order publication, and approves paid spend
if the evidence supports it. Group any required account or billing setup
with the relevant decision. The [standing workflow](../../AGENTS.md#workspace-and-workflow),
[shipping checklist](../Platform/Release.md#shipping), and
[verification policy](../Platform/Verification.md) govern repository and
release work.

## Launch calendar

**Monday, December 21, 2026** is the owner-approved launch date for the U.S. and all 172 eligible additional storefronts. Prepare review access, pitches, storefront checks and release-day copy before the owner’s trip the preceding week. The App Store Connect schedule uses the approved iOS 1.0.0 build 14. Local go-live times vary.

| Date | Work |
| --- | --- |
| November 25 target, November 30 latest for three weeks of lead time | Apple received the App Launch featuring nomination November 19. Apple’s nomination instructions recommend three weeks. Its general featuring page asks for at least two. Keep the earlier planning target. |
| November 23, morning Pacific | Sent three approved press batches. The first had ten emails at 8:00 a.m. The second had six emails and two editorial form submissions. The third had five creator and editorial emails at 10:44 a.m. One first-batch email bounced. |
| November 30, morning Pacific | Recheck replies, coverage and Press Preview signups. Review one follow-up for time-sensitive roundup desks that are still silent. Sending requires owner approval. |
| December 21–23 | Confirm owner availability for urgent purchase or crash issues. Verify downloads and the Full Game offer in the U.S. and representative international storefronts, then use the evergreen launch trailer and approved launch-day outreach. |

A Christmas-week release gives press fewer ordinary workdays after launch, so prioritize advance review access. Give the public a date rather than an exact hour. Apple says a manually released version may take up to 24 hours to appear. [Featuring lead time](https://developer.apple.com/help/app-store-connect/manage-featuring-nominations/nominate-your-app-for-featuring/) · [Release timing](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/select-an-app-store-version-release-option)

## Starting point

- [x] Read **App Store Connect** on November 15, 2026. Version 1.0.0 build 13
  was **Waiting for Review**, **Full Game** was **Approved**, and the version
  used **Manual** release. The app and purchase were configured for the U.S.
  only. Apple's U.S. price point showed $4.99 customer price and $3.50
  estimated proceeds per unlock. Recheck the exact candidate and storefront
  before release. [App Store Connect](https://appstoreconnect.apple.com/apps/6811284921)
- [x] Locate the approved English iPhone and iPad galleries and the existing
  gameplay recordings in the primary checkout's
  `.DerivedData/Deliverables/Release/AppStoreLaunch-Nov7/` and
  `.DerivedData/Deliverables/Release/AppStoreLaunch-Nov8/`. The approved
  localized screenshot package is under
  `.DerivedData/Deliverables/Release/InternationalPrep/` for a later update.

## Positioning and audience

Use the shared-hand sentence below as the opening pitch. Target single-player strategy and fantasy card RPG readers. Keep outreach high-level. Describe the free download and one-time full-game unlock. Use US$4.99 for U.S. copy and verify the customer price before quoting any other storefront.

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

To rebuild on this Mac, run `python3 Scripts/PressKit/build.py <LaunchMarketing-Nov17> <fresh-output-directory>`. It renders the cleaned Ranger and Fox end card and packages the 6144 × 4096 transparent logo. Pass `--branded-trailers <folder>` to reuse the approved render from `Scripts/PressKit/brand.py`. It uses the “Coming to iOS” reel from `channel-edits/countess-press-2026-12-21/` and shares the curated screenshots and copy under `Website/press` with the public edition. The developer cleared the Countess soundtrack for press use on November 19. Add a live store URL only after verifying it opens the product page.

### Pitch selection

Give the recipient enough context to place the game in a short one-to-one
email. Put the press kit first on a standalone line, bold its linked label,
and name the assets it contains. Put the TestFlight preview and the appropriate
public App Store storefront link on the secondary line. For release lists, put the date and
platform in the subject or near the opener. For creators, include the silent
gameplay download. Keep named character combos and detailed rules in the
game and press materials. Each pitch should stand on its own without a
question, feedback request, or reply to arrange access.
[Muck Rack’s media pitching guide](https://muckrack.com/resources/guides/media-pitching)

For future copy reviews, ask independent readers to name the genre and describe a decision the player makes after reading just the opening. Then compare which accurate opening they remember. Use the outreach tracker for results. This small, targeted batch gives evidence about individual placements and reader interest. [Muck Rack’s 2026 journalist survey, p. 31](https://media.muckrack.com/documents/State_of_Journalism_2026_1.pdf)

## Press outreach tracker

| November 23 batch | Email dispatch | Editorial form receipts | Bounces | Editorial replies | Published coverage found |
| --- | ---: | ---: | ---: | ---: | ---: |
| First, 8:00 a.m. Pacific | 10 | 0 | 1 | 0 | 0 |
| Second, morning Pacific | 6 | 2 | 0 | 0 | 0 |
| Third, 10:44 a.m. Pacific | 5 | 0 | 0 | 0 | Pending check |
| Total | 21 | 2 | 1 | 0 | 0 found before the third batch |

Gmail Sent confirms dispatch. Its delivery notice says SNAPP Attack's server
rejected the message with `554 5.7.1 Relay access denied`. Hold that route until
a current editorial contact is verified. The two form receipts are Mobi.gg
and 4Gamer. The third batch went to Tekkan, MrMacRight, WithZack, Engadget
and TapSmart. Vandal and Retcon remain in Drafts.

The November 23 dispatch check included all 21 sent threads and the sending
mailbox for replies and delivery notices. Coverage was last checked before the
third batch. Recheck all three batches on November 30. Record each outlet's
reply date, disposition and next action, and each placement's URL and
publication date. The private ledger with thread references
and per-outlet status is at
`~/.local/share/trinket/press-outreach/2026-11-23/Tracker.txt`.

| Checked | TestFlight group | Enrolled | Change from pre-send baseline | Link capacity | Active press build |
| --- | --- | ---: | ---: | ---: | --- |
| November 23, after the third batch | Press Preview | 0 | 0 | 50 | 13, expires February 11, 2027 |

Read Press Preview enrollment in App Store Connect. Log each check date and
the change since the last check. The batches share an invite, so signups are
a group total. Attribute interest to an outlet only when the outlet identifies
itself. Keep enrollment, editorial replies and coverage as separate measures.

**Follow-up.** Review the list on Monday, November 30, one week after the
pitches and after U.S. Thanksgiving. If approved, use one short, same-thread
note for silent roundup desks with time-sensitive calendars, starting with
Pocket Gamer and Metro GameCentral. Leave bounced and held routes out. Use an
existing reply thread if an editor is already in touch. For form submissions
without a reply address, keep the receipt and skip repeat submissions. Use
December 21 as the alternative for suitable contacts that receive no advance
follow-up, after verifying their local listing offers downloads. Send only
one unsolicited follow-up per outlet across both dates.
[Journalist follow-up preferences](https://media.muckrack.com/documents/State_of_Journalism_2026_1.pdf#page=36)
· [U.S. Thanksgiving date](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/)

## Before launch

- [x] **Agents · still press kit.** Package five approved iPhone screenshots, icon artwork,
  game facts and a public contact. The November 17 release evidence contains the
  stills ZIP, eight individually drafted pitches, the App Launch nomination draft
  and the D7/D14/D30 reporting worksheet.
- [x] **Agents · prelaunch press kit.** The [press page](https://trinketrpg.com/press/) and downloadable offline ZIP are public. It includes eight captioned stills across iPhone and iPad layouts, artwork and the full-resolution transparent Ambush logo, a plain-text fact sheet, the Countess reel with a prelaunch ending, and silent creator footage. The launch cut with the App Store badge is separate. For interviews or review access, the kit points to the developer’s public contact.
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
- [x] **Agents · playable access.** The existing Press Preview group has a
  verified direct TestFlight link capped at 50 testers (raised from 20 on
  November 21). Include it in every
  approved direct press pitch alongside the public App Store URL and press
  kit. Check the build and capacity before dispatch. Keep the enrollment
  URL in direct correspondence and the private review packet. If a reviewer
  needs Full Game after release, prepare an authorized one-time offer code
  once Apple allows generation. Record
  redemptions separately from paid unlocks. [External TestFlight](https://developer.apple.com/help/app-store-connect/test-a-beta-version/invite-external-testers) ·
  [In-App Purchase offer codes](https://developer.apple.com/help/app-store-connect/manage-in-app-purchases/create-offer-codes-for-in-app-purchases)
- [x] **Owner · approve advance outreach.** Approved all three November 23
  batches. Record dispatch, delivery exceptions and coverage in the
  [press outreach tracker](#press-outreach-tracker).
- [x] **Agents · stage the launch review batch.** The private
  `Trinket-Launch-Review-Nov21/Review.md` packet in Release deliverables
  contains the first ten pitches with direct TestFlight access,
  launch-day posts, a press-page badge update, and the first-week reporting
  worksheet and collector. The launch-day press page and ZIP were built and
  checked privately for launch day. `Press-follow-up.md` has batch-specific
  Gmail searches and press reply snippets. The live tracker above owns the
  current follow-up dates.
  Run `ruby reporting/launch-check.rb` from the private packet for one
  read-only pass over the app and Full Game, sampled public pages, and
  first-week reporting. The pre-launch rehearsal verified 14 public
  pre-orders and 173 configured Full Game price points.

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
  includes pre-orders in its conversion metric. Mark the change from
  pre-orders to live downloads and inspect the periods separately where
  data permits. Keep the underlying assets stable. Wait for at least 90%
  confidence and a meaningful lift before applying a winner. A test that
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
- [ ] **Agents · publish the approved default header and run the header test.**
  After the preview test concludes, use **01 Forest Ambush (Existing game
  artwork)** as the default. Compare it with **03 Into the Forge (Sunburst)**
  and **01 Forest Ambush (Sunburst)** in English (U.S.), allocating 34% to
  the default and 33% to each alternate. Keep the preview, screenshots, and
  search-result artwork consistent across the three pages. App Store Connect
  blocked creating the header test while the preview test was in review.
  [Apple's test setup](https://developer.apple.com/help/app-store-connect/create-product-page-optimization-tests/create-a-test)
- [ ] **Agents · public checks.** Confirm the U.S. listing, build, free
  download, iPhone and iPad galleries, support and privacy links, and
  Full Game offer. In the native store, check that the first gallery
  items show actual combat and character choice, and that the 29-second
  preview remains legible with sound off. Review representative localized
  storefronts and on-device renders before directing spend to them.
  Use the release checklist for purchase and restore verification. Hold
  promotion while a listing, install, or purchase issue blocks players.
  Route confirmed defects to the release owner.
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
  Once the store check passes on launch day, swap the press kit to the
  [staged 60 fps download-badge trailer](LaunchTrailer.md#gameplay-feature-reel)
  and update the website badges. Push to `main` so GitHub Pages rebuilds
  both `Trinket-Press-Kit.zip` and `Trinket-images.zip`, then send approved
  launch messages and posts. Apple's link generator was available November
  26. Use the staged organic link for each group (press, creators, community,
  or social) to pool small sources. Existing pre-order posts can continue
  to use the ordinary link. Keep links reserved for paid campaigns in the
  private register below.
- [ ] **Agents · PixelPicked Launch Week.** Once Trinket can be downloaded
  from the App Store, set its PixelPicked development stage to **Released**,
  then submit the free Launch Week request for the earliest available slot.
  Record the confirmed campaign dates after PixelPicked approves the request.
  [Trinket listing](https://pixelpicked.com/game/QfxT1zEfOye/trinket) · [Launch Week](https://pixelpicked.com/features/launch-campaign)
- [ ] **Agents · pre-spend snapshot and follow-up.** Record the available
  pre-spend store data and the exact time of first paid delivery. If the
  first snapshot is short or reports are still catching up, record the
  gap and backfill it when data arrives. On launch days 7, 14, and 30, pull
  App Store impressions, product page views, first-time downloads,
  download-to-paid cohorts, Full Game purchases and net proceeds, refunds,
  and material support issues. Mark any launch reporting day that contains
  both pre-spend and paid activity. Use Sales and Trends to cross-check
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
- [ ] **Agents · localized galleries and 1.0.1 polish.** Add the approved
  localized iPhone and iPad screenshots, refreshed App Store keywords and
  description, direct `trinketrpg.com` support/privacy URLs, and a gentle
  milestone-triggered `requestReview()` prompt to the next editable version.
  Plan submission well before mid-December or in early January to avoid
  Apple's late-December holiday App Review slowdown. Verify each prioritized
  storefront before distributing market-specific links or local price claims.

## Paid test and budget

### When to start

- [ ] **Agents and owner · early launch check.** Review the first pilot at
  the first clean post-launch check. This can be in the first day or two
  if the correct U.S. build is downloadable, a fresh Full Game purchase
  and restore work, and there is no unresolved issue that blocks players
  from installing, playing, or purchasing. Verify the intended destination
  on iPhone, the ad account's readiness, the reporting path, and the
  campaign cap and end time. Capture the latest available pre-spend
  snapshot and obtain spend approval. Reporting latency can be backfilled
  during the pilot. Verify attributed results before a repeat or increase.
- [ ] **Owner · choose the ready pilot.** Apple Ads remains the first
  choice once the dedicated page is approved and can be selected. If
  review is still pending and an approved tagged traffic test is ready,
  that test can run first. Keep to one paid pilot at a time and record press,
  featuring, and other campaigns that overlap its dates.

### Store page and measurement

- [x] **Agents · verify page parity.** The U.S. English default page for
  version 1.1.0 and the custom page use the same preview, iPhone and iPad
  screenshot order, promotional text, and standard store header. The
  custom page's first submission had alternate copy. It was replaced
  November 26 by a standalone submission matching the default and is
  Waiting for Review. This pilot tests paid acquisition. The separate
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
| Off-store paid | Filter App Store Connect by the Apple campaign token for Reddit, Meta, TikTok, YouTube, or PixelPicked. Report each platform's outbound clicks separately from store downloads. | Filter detailed purchase rows by the same paid campaign token. Both variants share one token in each pilot, so use ad-level platform reports for creative delivery and clicks. |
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

### Advertiser credits

Before approving a campaign, check its account's Billing or Promotions
screen. Record the amount actually posted, eligible campaign types,
qualifying cash spend, enrollment and earn-by dates, use-by date, and any
taxes or fees. Favor credits already available and spend-to-earn offers
whose requirements fit an independently justified test. Qualified credits
can pay for a follow-up within its approved media cap. Keep campaigns on
fixed stop dates and check delivery near credit exhaustion. A promo deadline
does not change the go-live check or approved spend.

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
| TikTok | $42 proposed | The tagged Traffic draft is saved. TikTok and TikTok Ad Network are both selected. If the account's contract and billing blockers clear through self-serve, set TikTok-only placement before building the final ad group or rebuild if required. Verify the lifetime minimum and end time. [TikTok placements](https://ads.tiktok.com/resources/help/article/eligible-placements) · [TikTok budgets](https://ads.tiktok.com/resources/help/article/about-daily-budgets?lang=en) |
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
| Reporting access | Ongoing analytics enabled Nov 19 | Apple accepted the request. The download and purchase report catalogs are readable. Both had zero delivered instances before launch. Sales and Trends accepted the vendor number and returned its no-sales response for November 12 and 17. Verify the first delivered report after sales begin. The first-month reporting rehearsal is in Release evidence under `LaunchReadiness-Nov19/Reporting.md`. |
| Global launch date | Confirmed by owner | December 21, 2026 in the U.S. and 172 eligible additional storefronts. The prelaunch film and press fact sheet carry the date. |
| Launch candidate | Build 14 submitted for App Review | On November 19 at 5:28 p.m. Pacific, Apple confirmed version 1.0.0 (14) was Waiting for Review with manual release after build 13 was withdrawn. Submission `9d37fa8c-814c-4cb7-bd94-d05d98057908`. TestFlight opened 1.0.0 (14) over Wi-Fi. Ranger and Wolf remained at chapter 1, stage 1, and the save database and write-ahead log matched the pre-update backup byte for byte. After restore and sign-in, Options showed Full Game — Unlocked. Reuse this result and the prior first-purchase evidence for unchanged commerce behavior. [Hosted release checks](https://github.com/Talyen/Trinket/actions/runs/44630048041) passed with one coverage gap for declined Ask to Buy. The build comparison and device evidence are in `LaunchReadiness-Nov19/Candidate.md`. |
| U.S. App Store pre-order | Public and verified November 21 | Version 1.0.0 build 14. Apple confirmed United States only and the public page shows the expected December 21, 2026 release, Free, and In-App Purchases. [U.S. listing](https://apps.apple.com/us/app/trinket/id6811284921) |
| International App Store pre-order | Confirmed November 21 | App Store Connect shows all 173 pre-orders available with the same date and Full Game lineup. Public spot checks passed in 14 storefronts. |
| Press access | Direct link verified November 21 | Build 13 is attached to Press Preview and expires February 11, 2027. The direct link was initially capped at 20 testers. The current cap and enrollment are in the press outreach tracker. Apple rejected build 14 for external TestFlight because version 1.0.0 is closed to new beta review submissions. Build 13 remains available to press, and the App Store uses build 14. |
| Featuring nomination | Submitted November 19, updated November 21 | Apple confirmed nomination `9a7f1d2d-b137-40ca-af15-432c455ae3ab` stayed submitted with the December 21 date, 173 storefronts, a gameplay-led pitch, the press kit, trailer, still and App Store link. |
| First-week reporting | Reporting access verified before launch | The active Analytics request and four standard report catalogs were readable on November 21 with no daily instances. The Sales and Trends check returned explicit no sales for November 17. Capture the available pre-spend snapshot at the early launch check and backfill once reports arrive. Keep the D+7 snapshot as a reporting checkpoint. |
| Editorial review | Shared-hand opener selected | The preceding editorial drafts are in the retained Release folder `LaunchPitch-Nov20/`. The press page and offline downloads share one set of captions and release facts. The owner accepted the existing trailer. The second editorial pass covers press copy, outreach and image assets. |
| Press outreach dispatched | All three November 23 batches sent | [Press outreach tracker](#press-outreach-tracker) records dispatch, the single bounce, reply and coverage checks, and TestFlight enrollment. |
| Launch-day rehearsal | Private preview verified November 21 | The launch-day badge and fact sheet switch apply cleanly. The assembled press ZIP and both corrected videos passed integrity checks. Analytics access and a historical Sales and Trends no-sales response were verified. |
| Verified public launch | Pending | Verify U.S. and prioritized international downloads and Full Game offers. |
| Day 7, 14, and 30 sales and conversion snapshots | Pending | |
| Paid pilot decision and result | Pending | |
| Repeat and reserve decisions | Pending | |
| Localized screenshot upload | Pending | Approved gallery is staged for the next editable App Store version. |

For each checkpoint, record the reporting window, source, first-time
downloads, paid unlocks, refunds, net proceeds, spend, and decision.
Record the reason when a stage is skipped. At closeout, link the final
launch and spending decisions in the handoff and retire this plan under
the [plan lifecycle](README.md).
