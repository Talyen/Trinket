# App Store submission draft

Submission fields for existing App Store Connect app `6811284921`. These are
candidate-dependent drafts, not a statement of live portal or distributed-build
state. Match iCloud descriptions to the candidate build and the
[CloudKit release guide](CloudKitPreShipChecklist.md).
Product facts (identifier, pricing, Family Sharing) live in [Purchases.md](Purchases.md);
release prerequisites and commands remain in [Release.md](Release.md).

| Field | Draft |
|---|---|
| Subtitle | [Canonical English input](../../Localization/Store/English.json) |
| Primary category | Games |
| Games subcategories | Roleplaying; Strategy |
| Support URL | https://trinketrpg.com/support.html |
| Privacy policy URL | https://trinketrpg.com/privacy.html |
| Copyright | 2026 Ryan McIntire |
| Release method | Manual |
| Review sign-in required | No |
| Review contact | Ryan McIntire; rymcintire@gmail.com; phone supplied directly to App Store Connect |

## Localized submission fields

[Localization/Store/English.json](../../Localization/Store/English.json) owns the
canonical English app name, subtitle, promotional text, description, keywords and
Full Game product copy. Edit that input in the development task, then complete the
[agent translation workflow](Localization.md). Locale-specific, length-checked
submission files are generated under
[Localization/Generated/AppStore](../../Localization/Generated/AppStore/). Uploads
and publication remain in the authorized release process.

## Review notes

Trinket uses the device's iCloud account for automatic progress sync and has no in-app login. Without iCloud, progress remains local. Independent earned progress merges automatically, with conflicting saves retained as recovery backups. Reset Game Progress propagates to synced devices, but progress from an offline device can return when it reconnects. Reset does not remove Full Game ownership.

To review Full Game, open Options → Unlock Full Game. This one-time, non-consumable purchase unlocks the remaining chapters, modes, Heroes, and Companions; characters and upgrades are still earned through play. Options → Restore Purchases restores verified ownership, including eligible Family Sharing access. Options → Reset Game Progress clears gameplay progress but keeps Full Game ownership.

## Ad measurement privacy disclosure

The [public policy](../../Website/privacy.html) describes Apple's first-open
and verified Full Game conversion signals (1.2.2 and later) and the copies of
Apple's install reports that Apple may send to Tenjin: SKAdNetwork from 1.2.3
and AdAttributionKit from 1.2.6. [Attribution](../../Attribution/README.md#tenjin-via-apple-report-copies)
owns that configuration. The game includes no third-party SDK, shares no player
or device identifier and shows no tracking prompt.

App Store Connect showed Data Not Collected on December 24, 2026. That check
predates the AdAttributionKit copies, so confirm the answers against the current
policy at the next submission. Reassess them before adding any other report
recipient or event collector.

## Owner checks before submission

- Confirm ownership/licensing of all content; the App Review phone number is saved.
- Complete and review Apple's age-rating questionnaire against the actual visuals
  and gameplay; do not infer rights or content disclosures from the app's genre.
- Reconcile the App Privacy answers and these drafts with the shipped build,
  following the [release procedure](Release.md#keep-the-store-listing-current)
  for pages and answers and [Purchases.md](Purchases.md) for purchase behavior.
- Add release-build screenshots and choose the matching build only after release
  verification. The currently prepared store version and beta build versions can
  differ until that selection.

## Full Game purchase draft

App Store Connect product `6811501717` uses the existing identifier from
[Purchases.md](Purchases.md), with English description owned by
`Localization/Store/English.json` (**Unlock every chapter and game mode forever.**).


### Candidate evidence

Record portal checks, purchase/device outcomes and unresolved prerequisites in the
candidate's release handoff. Before submission, recheck the
[purchase prerequisites](Purchases.md#before-release), listing fields/screenshots,
matching version/build and storefront availability under [Release](Release.md).
A historical sandbox purchase does not establish current production agreements,
Family Sharing or CloudKit readiness.

## Cloud-enabled beta copy

Prepared for a cloud-enabled internal TestFlight update; do not use this
copy for a local-only build. Activation belongs to the
[CloudKit checklist](CloudKitPreShipChecklist.md#prepared-testflight-activation).

**What to Test:** Progress now syncs automatically between devices signed into the
same iCloud account. Play on one device, then reopen Trinket on the other. Check
Campaign progress, your party, equipment, and Homestead. Adventures, Homestead
collection, and upgrades remain available offline; reconnect to sync your progress.
Check that progress earned separately on both devices merges automatically.
Reset Game Progress propagates to synced devices, but progress from an offline
device can return when it reconnects. This is a development beta; use test progress.
