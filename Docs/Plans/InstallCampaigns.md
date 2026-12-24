---
type: execution-plan
status: active
created: 2026-12-24
updated: 2026-12-24
expires: 2027-01-20
---

# Dedicated iOS install campaigns

Prioritize [cost per first download](LaunchAds.md#repeat-or-stop). No MMP,
cross-app tracking or ATT prompt. Prefer no extra SDK. Keep campaign
eligibility, attribution, delivery and the Apple store sheet as four separate
checks. Use [device-filtered Apple reports](../../Attribution/README.md#click-to-first-download)
and verify the actual handoff. Never infer device behavior from the CTA.

## Google

The web form requires a download conversion action. The
[Google Ads API](https://developers.google.com/google-ads/api/docs/app-campaigns/create-campaign)
allows the advertiser to omit the explicit action for install volume.
That does not guarantee a usable default goal or iOS delivery. Google
[documents App campaign support in Scripts](https://developers.google.com/google-ads/scripts/docs/campaigns/app-campaigns).

- [Preview diagnostic](../../Attribution/google-install-preview.js) in the
  Trinket Google Ads account. Use Preview only. It guards against live
  execution, uses no external services, specifies a paused iOS App
  campaign and omits the download action. The diagnostic has no ads.
  An empty log or simulated change does not prove API eligibility.
- Dec 24 Pacific. The standalone preview passed at 3:12 pm. Google
  rejected inline campaign criteria. The [one-time setup](../../Attribution/google-install-pilot.js)
  without criteria passed Preview and finished with four successful
  changes at 3:18 pm. It created G8 paused, its $5/day budget, one
  group and an app ad. No schedule. The script alone has no geographic
  or language restrictions. Never enable an unconfigured copy.
- In Google Ads, saved US presence and English while paused. Read back
  United States, English, $5/day, App campaign and Install volume.
  Bidding explicitly warned that Trinket lacks a download conversion
  action. Keep G8 paused. No delivery or sheet evidence. The script
  requested Dec 24–25. Recheck dates and budget before any future run.
- Registered the iOS app in a new free Spark project under the Ads
  owner. Created a dedicated Trinket Analytics account under that same
  login, selected United States and linked it to Firebase. All four
  optional sharing settings off. Gemini off. Accepted the approved
  [Firebase](https://firebase.google.com/terms) and [Analytics](https://www.google.com/analytics/terms/us.html)
  terms. Spark still $0/month. Firebase confirmed Analytics enabled
  for Trinket! and the dashboard had no data. No SDK or player events.
  Subsequently linked the Trinket! iOS stream to Google Ads with both
  audience import and app/web metrics off. Verified the linked status.
  Firebase Events Config showed first_open permanently marked as a key
  event with no stream data. Marked it [non-personalized](https://support.google.com/analytics/answer/9494752)
  and verified its NPA label. Both Ads under Download and Analytics
  under Advertising → Conversion management showed no importable events.
  The preview now checks [hidden and enabled actions](https://developers.google.com/google-ads/api/docs/conversions/categories)
  before the campaign dry run. At 3:46 pm Pacific it returned zero Firebase
  iOS or GA4 actions. Import only the matching iOS first open once available.
  Do not invent a replacement event or count a launch as an
  attributed install. See the [development check](../../Attribution/README.md#google-first-open).
- Dec 24 simulator evidence. Firebase 13.3.0 created an installation ID
  even with all four consent settings denied. The first run also had
  a simulator signing issue, so it cannot isolate storage effects.
  On a clean, signed simulator with only analytics storage allowed,
  DebugView confirmed one each of first_open, session_start and
  user_engagement at 3:48 pm Pacific. Upload HTTP 204. No ATT request.
  IDFA inaccessible. The SDK reported on-device measurement unavailable
  with ad storage denied. This does not rule out aggregate reporting.
  At 3:49 pm both Analytics and the Ads query still returned zero
  importable actions. This test is developer traffic. No player build
  changed. Recheck on demand after processing before planning a release.
- Before any paid trial, verify the Apple app ID, US and English criteria,
  creative, policy review and billing limits. App campaigns use daily
  budgets. For a new test allow at most two Pacific calendar dates at
  $5/day with a fixed end date and a confirmed [2x daily billed limit](https://support.google.com/google-ads/answer/10486637).
  Do not start with an open-ended budget. Confirm the eligible goal,
  first impressions, Apple first downloads and SKAN reporting separately.
- For the Firebase fallback, inspect [IDFA-free Analytics Core and IDFV controls](https://firebase.google.com/docs/analytics/ios/configure-data-collection)
  and [ad consent defaults](https://developers.google.com/tag-platform/security/guides/app-consent).
  Denied ad user data [limits conversion exports](https://support.google.com/google-ads/answer/13802165).
  Verify that first open can actually be imported with those restrictions.
  Do not ship an SDK or enable analytics collection without auditing
  automatic events, identifiers, regional consent and disclosures.

## TikTok

Rechecked Dec 24. The setup dialog offered only TikTok SDK and a mobile
measurement partner. No Events API option appeared. The account reported
no events. The SDK’s [Limited Data Use flag](https://github.com/tiktok/tiktok-business-ios-sdk/blob/2a3a35560c2c0547f74869c58160946e29c0932c/TikTokBusinessSDK/Core/TikTokRequestHandler.m#L370-L393)
adds a field to the event after the anonymous ID is included. It does
not strip identifiers. TikTok [describes this feature](https://ads.tiktok.com/business/en-GB/blog/privacy-updates-improved-data-control-transparency-tools)
for specific US state opt-outs. No verified global no-matching mode.


Events Manager showed TikTok SDK as preferred connection, pending verification.
TikTok [documents standalone SDK setup](https://ads.tiktok.com/resources/help/article/how-to-integrate-tiktok-app-events-sdk).
[Verification](https://ads.tiktok.com/resources/help/article/how-to-generate-a-tiktok-app-id)
needs real events. Test events and Apple's postbacks do not complete that step.
Do not send synthetic production events or use the restricted app Events API.

Reviewed official iOS SDK 1.7.2. The [request builder](https://github.com/tiktok/tiktok-business-ios-sdk/blob/2a3a35560c2c0547f74869c58160946e29c0932c/TikTokBusinessSDK/Core/TikTokRequestHandler.m#L900-L967)
includes ATT status, IDFV and a persistent anonymous identifier. Suppressing
the prompt or disabling automatic events does not remove those fields.
[Disabling tracking blocks the normal event upload](https://github.com/tiktok/tiktok-business-ios-sdk/blob/2a3a35560c2c0547f74869c58160946e29c0932c/TikTokBusinessSDK/Core/TikTokEventLogger.m#L220).
The identifiers alone do not prove tracking. No verified configuration
establishes that these data avoid cross-company matching for ad measurement
under [Apple’s rules](https://developer.apple.com/support/user-privacy-and-data-use/).
Keep T5 as app traffic. Do not enable dedicated delivery until verification
and a compliant measurement path are both available.

Keep [Trinket’s Apple conversion writer](../../Packages/TrinketAppState/Sources/TrinketAppState/Purchases/AcquisitionConversion.swift)
as the single source of conversion value updates. No competing SDK updates.
