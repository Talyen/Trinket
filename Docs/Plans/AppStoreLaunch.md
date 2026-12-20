---
type: execution-plan
status: active
created: 2026-11-06
updated: 2026-12-20
expires: 2026-12-31
---

# Trinket App Store launch plan

Ship the first public iPhone and iPad release with iCloud progress sync and the
one-time Full Game unlock. Freeze feature scope for the candidate. Accept fixes
that close a release gate, then refresh the affected evidence on the resulting
revision. Follow the [standing workflow](../../AGENTS.md#workspace-and-workflow) and
[verification policy](../Platform/Verification.md).

Track promotion, launch-week reporting, and marketing spend in the
[launch marketing plan](LaunchMarketing.md).

The launch candidate is iOS **1.1.0 (15)**. On December 1, the owner
authorized publishing it to the existing pre-order. App Store Connect confirmed
**Pre-Order Ready for Sale**, with December 21, 2026 still scheduled in all 173
storefronts. Full Game remained approved, available and priced for launch in
the same storefronts. Keep feature scope frozen and reuse the existing iCloud
test results and deliberate test saves for affected candidate checks. A second
physical device is optional.
[App Store Connect availability](https://appstoreconnect.apple.com/apps/6811284921/distribution/pricing/availability)

## 1. Maintain the verified launch scope

The owner approved adapting the entire CI suite to the runner's available
toolchains, runtimes and working capabilities on November 7, including reduced
coverage. Prefer installed compatible environments over exact pins or mandatory
downloads. Record unavailable coverage explicitly; compiler errors, game assertions
and save/purchase defects remain failures. Never reuse unavailable scope as
passing test evidence. App Store compatibility remains at iOS and iPadOS 18.0;
automated coverage starts at 26 for both platforms.

- [x] Land and verify the iPad layout and CI repairs. Build 9 source `89c876218`
  passed all seven package groups, Smoke, unsigned device Release compilation,
  and the selected FullUI scope in hosted run `42544727912`. Critical journey
  assessment `42544727773` passed on the same revision. FullUI captured English
  and French; retain its other localization and StoreKit denial gaps explicitly.
- [x] Complete phone and tablet reward-return journeys and native-settings
  assessments. Each reward journey passed; each uncontrolled settings fallback
  passed five gameplay/navigation/merchant cases. Native text-size, Reduce Motion
  and native audits remain explicitly uncovered on the assessed runners.
- [x] Record installed runtime/model substitutions, English plus one rotating
  FullUI localization, deferred configurations and the known StoreKit denial-service
  gap. Keep complete localization and Duo rotation diagnostics available on demand.
  Live sandbox denial/retry and rendered language acceptance remain in sections 3–4.
- [x] Produce the signed candidate through [Release](../Platform/Release.md#produce-release-artifacts).
  The retained handoff identifies the candidate, executed scope, gaps, Xcode build,
  runtime and commit for each gate. Later CI-only repairs leave the candidate's
  game source unchanged. [CI policy](../Platform/VerificationInternals.md)
  · [Player coverage](../Platform/PlayerCoverage.md#ci-and-profiles)

## 2. Confirm App Store Connect prerequisites in parallel

- [x] Audit app `6811284921` and Full Game product `6811501717`. The Paid Apps
  Agreement, banking, tax and trader status are active. The owner accepted the
  updated Developer Program License Agreement on November 7. Full Game is $4.99
  in the U.S., with Family Sharing enabled. The draft app is free and available
  in the U.S. on release, matching the existing purchase storefront.
- [x] Prepare version `1.0.0` with manual release, all nine listing and purchase
  localizations, review contact and cloud-enabled review notes. The owner
  confirmed content rights; the portal declaration is saved. Age-rating answers
  are complete. Publish the App Privacy response, Data Not Collected, consistent
  with local data, private iCloud sync and Apple-managed purchases and diagnostics.
  Support and privacy URLs are configured. [Field ownership](../Platform/AppStoreMetadata.md)
- [x] Upload the Full Game review image. Apple processed the native English
  offer capture with a matching checksum before submission.
- [x] Associate candidate build `1.0.0 (9)` with the draft store version. Readback
  confirms build 9 and manual release. The signed archive and export
  passed encryption, signature and Production entitlement checks with iCloud enabled.
- [x] Finalize the owner's ten iPhone screenshots, including Mud Elemental moment
  `146`. Remove all remaining unapproved alternatives. Rate all 156 capture attempts for
  composition, readability, game clarity, artwork and variety. Remove older
  unapproved images at the owner's request; preserve the ten approved originals,
  App Store-style carousel, current review package and audit metadata.
- [x] Prepare ten iPhone upload assets. Remove fully opaque alpha channels from
  `88`, `105` and `139`, preserving every decoded RGB pixel and the native dimensions.
  Keep byte-identical originals separately. The selected 1179×2556 and 1206×2622
  images match Apple's Dynamic Island medium-display category.
  [Current screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/)
- [x] Capture and obtain owner approval for ten native portrait iPad counterparts.
  Prepare the 2064×2752 originals for Apple's required 13-inch display category.
- [x] Record the owner's final order for each device family and use numbered
  filenames in the upload packages.
  - iPhone: `146`, `105`, `08`, `88`, `86`, `98`, `72`, `139`, `10`, `16`.
  - iPad: `191`, `187`, `181`, `186`, `185`, `197`, `184`, `188`, `182`, `183`.
- [x] Upload the owner's two ordered galleries to the primary English draft.
  App Store Connect processed all twenty assets in the approved order with
  matching checksums and native dimensions.
- [x] Verify the requested iPad sizing before store capture. The 13-inch iPad Pro
  simulator on iPadOS 27.0 showed the larger hand, the center card barely clipping
  the bottom edge, and combatants clear of the fan. Seven focused layout tests
  passed, including existing phone and Duo checks. Playing all three cards dealt
  the next hand with normal turn timing. The screenshot launch's sixty-second
  turn delay is intentional; it is not the shipping default. Hosted qualification
  passed after the layout changes landed.

## 3. Qualify the signed candidate on devices

Cloud-enabled TestFlight `1.0.0 (9)` from `89c876218` is available in Personal
Testing with Apple-confirmed symbols. App Store Connect identifies it as
`24b7d195-eeaf-450b-90f9-dcab20e59ced`; the signed export and Apple readback
both report minimum OS 18.0. Use deliberate test saves for acceptance. The owner
waived preservation of their personal beta save.

- [x] Use the [TestFlight workflow](../Platform/Release.md#local-testflight-deployment)
  for the exact candidate, with qualified hosted journey proof and the documented
  FullUI release gate. Use a shipping Xcode and SDK that satisfy
  [Apple's upload requirements](https://developer.apple.com/news/upcoming-requirements/).
  Verify the exported Production entitlements and cloud setting. Confirm Apple
  processing and internal availability, and retain the receipt, archive and matching dSYMs.
- [x] Confirm candidate `1.0.0 (9)` through CoreDevice on the connected iPhone
  14 Pro running iOS 27.2. The installed app is the owner's TestFlight update.
- [x] Authorize the separate XCTest runner on the iPhone. It exercised the
  installed TestFlight candidate over Wi-Fi.
- [x] Resume Campaign Stage 1-6 after returning from the Home Screen. Claim the
  victory, then terminate and reopen the app. Gold went from 8 to 14 and stayed
  at 14 after relaunch. Campaign stayed on the newly unlocked Stage 1-7.
- [x] The owner verified offline battle return on the installed build. With
  Airplane Mode on and Wi-Fi off, they returned from the Home Screen and played
  a card. XCTest separately verified battle return and reward persistence over
  Wi-Fi.
- [x] On the signed build, switch the active Campaign hero from Ranger to Knight
  and back. Equip and unequip a weapon through Ranger's loadout. Open the
  Homestead wallet, Farming, Wheat Field, and its upgrade cost sheet.
- [x] Review available build 9 TestFlight evidence. App Store Connect returned
  zero screenshot feedback entries, crash feedback entries, and diagnostic
  signatures. The performance endpoint returned no metric categories. Device
  screenshots show artwork in the tested flows. Frame timing, memory and
  thermal measurements remain unavailable for this signed-device run.
  [Player coverage](../Platform/PlayerCoverage.md)
- [x] Reuse the existing iCloud test results, confirmed by the owner on November 7.
  Source review found no sync, schema or merge behavior changes since build 66.
  Keep Development and Production observations identifiable in the handoff;
  investigate affected save-preservation behavior if candidate changes invalidate it.
  [CloudKit release checks](../Platform/CloudKitPreShipChecklist.md)
- [x] Verify that the existing **Full Game** entitlement remains unlocked after
  cold relaunch of the signed candidate. The iPhone already had Full Game access.
- [x] Reuse the prior Full Game purchase and restore checks confirmed by the
  owner. StoreKit transaction and entitlement code has not changed since
  `c25602f09`, and build 9 passed hosted purchase smoke. The build 9 device run
  exercised existing ownership.
- [x] Record the coverage limits in the candidate handoff. Build 9 lacks fresh
  live transaction evidence for Family Sharing, pending approval and denial,
  refunds or revocation, and ownership across a progress reset.
  [StoreKit release checks](../Platform/Purchases.md#before-release)

## 4. Prepare the handoff and submit for review

- [x] Lock the owner's updated November 8 iPhone selection:
  `08` Ranger, `10` Rogue, `16` Wolf, `72` Blacksmith,
  `86` The Blood Countess detail, `88` Explore on Ryan's iPhone,
  `98` Living Armor moment 02, `105` Fox inspect,
  `139` Blackfletch Unique detail, and `146` Knight/Bear versus Mud Elemental moment 06.
  Remove Slime Battle (`01`), Bear (`17`), Crucible (`77`) and Ranger talent categories (`133`).
  Preserve byte-identical originals and selected copies in the release
  deliverables, with hashes in `selected-screenshots.json`.
- [x] Replace the incorrect Wishing Well previews (`122`–`129`) with exactly two
  standard Collection Unique details: `139` Blackfletch and `140` Kingbreaker.
  Correct Collection's existing item launch route to resolve the Unique catalog.
  Verify both pages without a Wish action in the updated local Debug build.
  Blackfletch (`139`) is in the final set. Kingbreaker (`140`) and all talent
  alternatives were removed when the owner finalized the ten images. Preserve
  their ratings and deletion records as historical evidence.
- [x] Prune older unapproved gallery images and superseded review archives, as
  authorized by the owner. Rebuild the approved package and gallery around the
  ten approved originals and no older unapproved alternatives. Preserve audit metadata for all
  156 earlier attempts, including the 146 removed images. Retain the separate
  purchase review image, recordings, release artifacts and CI diagnostics.
- [x] Preserve capture provenance. Most retained images use hosted Debug source
  `7f7a02022`, whose game and UI source match signed candidate `64b9053db`.
  Explore (`88`) is an unchanged native 1179×2556 capture from the owner's iPhone
  14 Pro, with installed TestFlight `1.0.0 (8)` verified. It establishes the
  visible Explore layout; signed-candidate gameplay and purchase acceptance
  remain open. The two corrected Unique captures use a local build from `7007e47e6`
  plus the Collection launch-route fix; their source patch and build metadata are
  retained separately. This route correction is not in signed candidate build 8.
  The new battle frames use local source `b83553691`, whose app source matches
  `586eb15f5`: hosted app compilation, all seven package shards and six Smoke cases
  passed. Keep that source identity separate from the signed candidate.
  The carousel preserves native aspect ratios without image padding.
- [x] Capture sixteen mid-battle autoplay moments: eight Knight/Bear versus
  Mud Elemental frames (`141`–`148`) and eight Wizard/Library Owl versus
  Plague Doctor frames (`149`–`156`). Use Campaign Stage 1-3 and Serpent Hollow
  Floor 4, respectively, with native party selection and Auto Battle enabled.
  The owner selected `146`; remove the other fifteen marketing frames and the
  obsolete batch package. Retain the recordings, sampling windows and seeds,
  individual ratings, and the selected native frame in the final package.
- [x] Recreate the same ten scenes on iPad in portrait, as chosen by the owner.
  Retain 24 refreshed native 2064×2752 candidates (`181`–`204`): eight static counterparts,
  eight Ranger/Wolf versus Living Armor autoplay variants, and eight Knight/Bear
  versus Mud Elemental autoplay variants. Individually inspect and rate every
  image; preserve random sampling windows, seeds and native recordings.
  The 13-inch iPad Pro simulator runs iPadOS 27.0 with local Debug source
  `71b00f851`. Hosted run `42527753265` passed app compilation, all seven package
  groups and Smoke, with successful executed-coverage markers. Preserve native
  page inspections and card animations. The ten approved iPhone originals remain
  byte-identical. There are now 204 historical ratings, 20 approved current gallery
  images, 38 inactive iPad originals retained as evidence, and 146 historical
  deletions.
- [x] Record the owner's approval of static iPad counterparts `181`, `182`, `183`,
  `187`, `188`, `184`, `186`, `185`, Living Armor variant `191` and Mud Elemental
  variant `197`. Each device family has ten approved images in the final order
  recorded above.
- [x] Prepare the ten approved iPad upload assets. Remove fully opaque alpha
  channels from the eight static PNG copies, preserving every decoded RGB pixel
  and native 2064×2752 dimensions. Keep both battle PNGs and all selected originals
  byte-identical. Rebuild the twenty-image approved-original package and separate
  upload packages; remove unselected battle variants from the active gallery.
- [x] Correct the iPad layout issues exposed during screenshot review. Replace
  fixed inspection detents with native `.page` sizing; the 13-inch simulator now
  presents a 928×1312-point detail page instead of a 580×660-point form.
  Expand Explore with 40-point side margins and extra vertical padding while
  fitting Spires and Labyrinth above the tab bar. Scale floating combat feedback
  up to 2× with actual portrait dimensions while retaining peak-footprint fitting
  and stable, prewarmed 2× raster resolution.
  Verify the Ranger inspection, both Explore cards, native drag dismissal and
  live Living Armor autoplay feedback on iPadOS 27.0. Preserve before/after
  examples and the recording separately from owner-approved marketing images.
- [x] Refresh all 24 iPad marketing candidates after these layout corrections.
  Review every image and retain individual ratings, native recordings and random
  sampling provenance. The earlier `157`–`180` batch remains comparison evidence
  and must not be treated as captures of the corrected UI.
- [x] Include the Collection route and iPad layout corrections in signed build 9.
- [x] Verify the two uploaded display sets through App Store Connect readback.
  The iPad gallery uses native 2064×2752 portrait assets in the 13-inch set.
  Apple generated smaller renditions of both lead screenshots at their native
  aspect ratios. Other localizations have no uploaded screenshot overrides.
- [x] Inspect the signed-in Media Manager previews. The medium Face ID and
  Home Button iPhone groups use the existing approved iPhone assets. The
  11-inch iPad group uses the approved 13-inch iPad assets. Retain the rendered
  previews and App Store Connect readback with the candidate handoff.
  [Apple screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/)
- [x] Deliver the candidate handoff with the source commit, Apple build ID,
  linked CI runs, device and OS results, reused evidence, screenshots and portal
  status. The owner authorized submitting this candidate.
- [x] Submit iOS `1.0.0 (9)` and the first Full Game non-consumable together
  for App Review. Apple returned **Waiting for Review** for both items in
  submission `6a94d8c4-a0b4-4527-ba55-e739cb90be4c` and confirmed manual
  release. The review notes cover offline play and the Options path to Full Game.
  [Apple purchase submission](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-in-app-purchase/)

## 5. Complete the App Store launch

- [x] Publish the approved U.S. pre-order for December 21, 2026 with iOS
  1.0.0 build 14. On November 21 the public page showed the expected date and
  its offer was a pre-order.
  [U.S. App Store listing](https://apps.apple.com/us/app/trinket/id6811284921)
- [x] Publish the approved iOS `1.1.0 (15)` to the existing pre-order on
  December 1. Build 15 adds the seven-chapter campaign, 14 equipment affixes,
  and the direct support URL in all nine store localizations. Its hosted
  release checks passed with the declined Ask to Buy scenario uncovered.
  [Hosted release verification](https://github.com/Talyen/Trinket/actions/runs/45689150223)
- [x] Compare Apple’s territory and pricing records before and after the
  update. The same 173 storefronts retained the December 21 pre-order and the
  approved Full Game non-consumable, with every scheduled price preserved.
  Fourteen sampled public listings still offered pre-order. Private readbacks
  are under `~/.local/share/trinket/launch-reporting/2026-12-01-build-15/`.
  [Apple’s version-update procedure](https://developer.apple.com/help/app-store-connect/manage-your-apps-availability/publish-for-pre-order/#version-updates-during-pre-order)
- [x] On December 20, App Store Connect showed iOS **1.2.0 (19)** ready
  for pre-order distribution. The U.S. lookup returned 1.2.0. All 173
  enabled storefronts retained December 21 and Full Game was approved.
  [Hosted release verification](https://github.com/Talyen/Trinket/actions/runs/49013709791)
- [ ] Before the owner’s trip, assign coverage for the first international and
  U.S. checks and support through December 23. Name who can hold promotion
  and who can take an App Store Connect action if a critical issue surfaces.
  Use Apple’s territory start times to plan the first checks.
  [Storefront start times](https://developer.apple.com/help/app-store-connect/reference/pricing-and-availability/app-store-pricing-and-availability-start-times-by-country-or-region)
- [x] Schedule the public website and press kit to switch automatically after
  Apple’s U.S. storefront shows the free download for 1.1.0. Pages publishes the
  badges, copy, trailer, fact sheet and downloads together.
  [Release automation](LaunchMarketing.md#launch-day-and-the-first-month)
- [ ] At go-live, confirm a fresh public App Store install of build 19, the
  opening battle, a live Full Game purchase and restore, and the support link.
  Check downloads and the Full Game offer in the U.S. and selected international
  storefronts before directing traffic there. Pause promotion for blocked
  installs, launch crashes, purchase or restore failures, or save loss. Route
  the issue to the release owner and refresh affected qualification before
  submitting a fix.
  [Player report triage](../Platform/Release.md#triage-a-player-report)
  · [Apple expedited review](https://developer.apple.com/help/app-review/after-submitting-for-review/request-expedited-review)

Retain the candidate handoff with the release evidence. After launch verification,
move durable changes into their canonical owners and remove this plan.
