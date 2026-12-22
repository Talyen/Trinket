---
type: execution-plan
status: active
created: 2026-11-06
updated: 2026-12-22
expires: 2026-12-31
---

# Trinket App Store launch plan

Close out the first public iPhone and iPad release with iCloud progress sync and
the one-time Full Game unlock. Trinket launched December 21, 2026. Only the open
items in [section 5](#5-complete-the-app-store-launch) remain; sections 1–4 are
complete and keep only their evidence and known gaps. Git history of this file
holds the full checklist. Follow the
[standing workflow](../../AGENTS.md#workspace-and-workflow) and
[verification policy](../Platform/Verification.md).

Track promotion, launch-week reporting, and marketing spend in the
[launch marketing plan](LaunchMarketing.md).

## 1. Maintain the verified launch scope

Complete. On November 7 the owner approved adapting CI to the runner's available
toolchains and runtimes, including reduced coverage. Record unavailable coverage
explicitly and never reuse it as passing evidence; compiler errors, game assertions
and save/purchase defects remain failures. App Store compatibility stays at iOS and
iPadOS 18.0; automated coverage starts at 26 for both platforms.

- Build 9 source `89c876218` passed hosted run `42544727912` and critical journey
  assessment `42544727773`.
- Uncovered on the assessed runners: native text size, Reduce Motion, native
  audits, StoreKit denial, and FullUI localizations beyond English and French.
  [CI policy](../Platform/VerificationInternals.md)
  · [Player coverage](../Platform/PlayerCoverage.md#ci-and-profiles)

## 2. Confirm App Store Connect prerequisites in parallel

Complete for app `6811284921` and Full Game product `6811501717` ($4.99 in the
U.S., Family Sharing enabled). Agreements, banking, tax, trader status, content
rights, age rating and the Data Not Collected privacy response are in place.
[Field ownership](../Platform/AppStoreMetadata.md)

Approved gallery order, by capture number:

- iPhone: `146`, `105`, `08`, `88`, `86`, `98`, `72`, `139`, `10`, `16`.
- iPad: `191`, `187`, `181`, `186`, `185`, `197`, `184`, `188`, `182`, `183`.

## 3. Qualify the signed candidate on devices

Complete for `1.0.0 (9)`, App Store Connect build
`24b7d195-eeaf-450b-90f9-dcab20e59ced`. Battle return, reward persistence, loadout
changes, offline play and existing Full Game ownership passed on an iPhone 14 Pro
running iOS 27.2. iCloud and purchase/restore results were reused from earlier
builds with the owner's confirmation.

- No signed-device evidence exists for frame timing, memory or thermal behavior.
- Build 9 lacks fresh live transaction evidence for Family Sharing, pending approval
  and denial, refunds or revocation, and ownership across a progress reset.
  [StoreKit release checks](../Platform/Purchases.md#before-release)

## 4. Prepare the handoff and submit for review

Complete. iOS `1.0.0 (9)` and Full Game were submitted together in
`6a94d8c4-a0b4-4527-ba55-e739cb90be4c`. The approved originals, upload packages,
ratings, recordings and capture provenance are retained with the release
deliverables, with hashes in `selected-screenshots.json`.

## 5. Complete the App Store launch

- [x] Publish the pre-order for December 21, first with 1.0.0 build 14 and then
  `1.1.0 (15)` on December 1, preserving the date and every scheduled price in
  all 173 storefronts. Build 15 release checks passed with the declined Ask to Buy
  scenario uncovered. Private readbacks are under
  `~/.local/share/trinket/launch-reporting/2026-12-01-build-15/`.
  [Hosted release verification](https://github.com/Talyen/Trinket/actions/runs/45689150223)
  · [U.S. App Store listing](https://apps.apple.com/us/app/trinket/id6811284921)
- [x] On December 20, App Store Connect showed iOS **1.2.0 (19)** ready
  for pre-order distribution. The U.S. lookup returned 1.2.0. All 173
  enabled storefronts retained December 21 and Full Game was approved.
  [Hosted release verification](https://github.com/Talyen/Trinket/actions/runs/49013709791)
- [x] Schedule the public website and press kit to switch automatically once the
  U.S. storefront shows the free download.
  [Release automation](LaunchMarketing.md#launch-day-and-the-first-month)
- [ ] Before the owner’s trip, assign coverage for the first international and
  U.S. checks and support through December 23. Name who can hold promotion
  and who can take an App Store Connect action if a critical issue surfaces.
  [Storefront start times](https://developer.apple.com/help/app-store-connect/reference/pricing-and-availability/app-store-pricing-and-availability-start-times-by-country-or-region)
- [ ] At go-live, confirm a fresh public App Store install of build 19, the
  opening battle, a live Full Game purchase and restore, and the support link.
  Check downloads and the Full Game offer in the U.S. and selected international
  storefronts before directing traffic there. Pause promotion for blocked
  installs, launch crashes, purchase or restore failures, or save loss. Route
  the issue to the release owner and refresh affected qualification before
  submitting a fix. The marketing plan records U.S. production checks on
  December 21 and 1.2.1 in the U.S. lookup on December 22; confirm which of
  these checks they covered before closing this item.
  [Player report triage](../Platform/Release.md#triage-a-player-report)
  · [Apple expedited review](https://developer.apple.com/help/app-review/after-submitting-for-review/request-expedited-review)

Retain the candidate handoff with the release evidence. After launch verification,
move durable changes into their canonical owners and remove this plan.
