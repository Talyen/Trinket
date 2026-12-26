---
type: execution-plan
status: active
created: 2026-12-24
updated: 2026-12-25
expires: 2027-01-20
---

# Dedicated iOS install campaigns

Prioritize [cost per first download](LaunchAds.md#repeat-or-stop). Keep cross-app
tracking and ATT prompts out of the player build. Keep campaign
eligibility, attribution, delivery and the Apple store sheet as four separate
checks. Use [device-filtered Apple reports](../../Attribution/README.md#click-to-first-download)
and verify the actual handoff. Never infer device behavior from the CTA.

## December 25 TikTok verification

Events Manager lists Trinket iOS as Verified. Only OwnerSession appeared
in the checked event table. Exclude it. Neither the cause of verification
nor a player install was established. Tenjin support still showed its
automated acknowledgment. Keep SDK integration and partner callbacks off.

T6 active. US 18+ dedicated App Install. The picker
accepted Trinket and showed real-time eligibility. SKAN checked.
Optimization Install, Maximum results, automatic targeting, eligible
placements including TikTok Ad Network, Apple App Store. Recommended
setup scored 100. Confirmed $25 lifetime at group level. Scheduled
Dec 25 08:25 to Dec 26 08:25 Pacific. Review consumed part of the window.
Both traffic campaigns paused before funding. Confirmed $25 available
after one manual payment. Auto recharge off.

Six existing vertical clips, Short, Staff, Companion, Wizard, Treant
and Countess. No automatic addition of new media. Ads only. Removed the duplicate AI wording from ad copy. Checked
all six videos in the separate disclosure picker and verified the native
AI label in preview after reopening. Confirm after navigation because the
draft checkbox reset. Use platform disclosure controls wherever applicable.
Dec 25 Pacific. All six active. Four earlier cropped files deleted.
Treant $0.81, 55 impressions, four clicks. Countess $0.20, 20 impressions,
no clicks. No impressions on the other four yet. MMP displayed zero
with no ongoing player signal. Do not compute CPI.

- T6 A control. Three free chapters. / Pick a companion. / Play offline. /
  One shared hand. / Ad-free battles.
- T6 B Choices created and in review. Same six files and group budget,
  disclosure selected for all six. Who gets the next card? / A bear or a
  frost whelp? / Two allies. One hand. / Try 3 chapters free. / Attack or defend?

One pooled test with uneven allocation. Record spend, impressions,
destination clicks and reported installs by placement and clip where
available. If the network takes most spend and results are measurable,
compare T7 TikTok-only with identical audience, assets, destination and
$25 lifetime. If delivery or reporting fails, diagnose that first.
T7 is a plan only. Do not count blank install fields as zero.

[TikTok's guidance](https://ads.tiktok.com/resources/help/article/how-to-set-up-attribution-source-selection)
recommends MMP attribution and MMP signals for SKAN users and calls
for complete signal postbacks. Restored those defaults after checking
SAN, which selected App Events SDK signals. Neither receives ongoing
player events in our current setup. SKAN reporting is separate. Check
actual delivery, Apple first downloads and delayed SKAN results before
scaling. Treat the score as setup guidance only.

## Tenjin

Dec 24 Pacific. Registered Trinket! (Apple 6811284921) on the free plan.
Check account usage before scaling beyond 2,000 monthly conversions.
Keep both the app key and test-device ID out of Git.

- [Simulator pilot](../../Attribution/README.md#tenjin-simulator-pilot):
  SDK 1.21.0 in a minimal XCTest host with the game bundle ID. Missing
  credentials and the wrong IDFV skipped initialization. Registered the
  simulator as a test device before connecting. Tenjin verified one
  sandbox open. ATT remained unauthorized and unchanged. No paid
  attribution, first download, channel eligibility or purchase was proven.
- The event displayed Limit ad tracking true, developer device ID,
  IP address, country and app metadata. The [iOS SDK](https://github.com/tenjin/tenjin-ios-sdk/tree/1.21.0)
  requires IDFV and declares tracking in its manifest. Restricting device
  parameters does not establish that partner matching is safe without ATT.
  Keep the SDK out of releases pending a review of actual partner data
  flows, disclosures and [Apple’s tracking rules](https://developer.apple.com/app-store/user-privacy-and-data-use/).
- No network callbacks enabled. [TikTok](https://tenjin.com/docs/tiktok-for-business-setup/)
  accepted the Tenjin integration key in the app setup guide for the
  existing Trinket source. Tenjin confirmed one TikTok channel and
  Postbacks Off. TikTok still showed Pending verification and preferred
  TikTok SDK. Check the partner status separately before bidding.
  Account authorization for spend import does not verify the app.
- [Google](https://tenjin.com/docs/google-ads-setup/)
  showed the Tenjin iOS link as Active for the correct App Store ID.
  Saved that Link ID in Tenjin with all postbacks off. The Google
  integration requires more device parameters than this pilot.
  Avoid counting a Firebase and Tenjin open twice. Keep the current
  Apple conversion writer and measure first downloads separately.

Evening update. Changed TikTok's preferred connection from SDK to Mobile
measurement partner. Verified the Tenjin integration key label after
reload. Still pending. [TikTok](https://ads.tiktok.com/resources/help/article/how-to-generate-a-tiktok-app-id?lang=en)
verifies connections independently and may require unattributed events.
[Tenjin](https://tenjin.com/docs/tiktok-for-business-setup/) advises allowing
three consecutive days with 3–5 attributed installs. Do not count the
sandbox open or assume waiting alone enables bidding. A production test
needs a reviewed event path and an enabled install postback.

### December 24 evening connection check

Tenjin Channels showed Connected and Postbacks Off for both networks.
TikTok's App ID matched. Customize names & user filters offered Install
for **All users**, with no audience selector on that row even with the
unsaved switch on. Reverted it and verified Off. IAP, ad revenue,
subscriptions and re-engagement remain off. TikTok still showed pending
MMP verification. [TikTok’s verification instructions](https://ads.tiktok.com/resources/help/article/how-to-generate-a-tiktok-app-id?lang=en)
allow attributed or unattributed MMP events. The connection status and
campaign eligibility are separate checks. An owner event cannot supply
ongoing player measurement. Keep T5 isolated until the install objective
is selectable and has a viable signal.

### Google event check

Dec 25. The [private Firebase Release candidate](../../Attribution/README.md#google-first-open)
compiled for generic iOS without signing. Verified the packaged consent
defaults, disabled vendor ID and launch argument. No install or event sent.
The Analytics conversion picker was empty. Recheck after link propagation.
Use a genuine consented test install only if needed. Confirm the iOS stream
and first_open in Analytics, then import once as secondary in Google Ads
before considering bidding. Avoid duplicate imports from Tenjin. No need
to wait for 1.2.3 to check Google, and no public Firebase SDK in that build.


Dec 25 Pacific. Google Ads → Data manager → Third-party app analytics →
Manage showed Owner, Active, Tenjin and iOS 6811284921. Compared the
Link ID directly with Trinket → Channels → Google Ads. Exact match.
View stats listed Trinket iOS, **0 hits and 0 unique events in seven days**.
Tenjin Install off, All users, inherited Link ID. Revenue and trial switches
off. Empty Postbacks Health only rules out displayed errors. Tenjin support
still waiting for a teammate. Google listed only YouTube subscriptions
and follow-on views on Dec 25. Do not recreate the link.

1. Keep G8 paused. The public app lacks a Tenjin SDK event source.
   Apple postback copies in 1.2.3 do not create partner first opens.
   The previous private device already counted as installed. Never
   relabel a repeat session or use owner events for bidding.
2. Pending support and approval of player data handling, assess
   [Tenjin Google Ads ICM](https://tenjin.com/docs/google-ads-setup/)
   and its [native instructions](https://docs.google.com/document/d/1msE3Pmo80pNbaxMEchELPcPwxZ-PLUtKzGe8M0kzZGw/edit).
   They add GoogleAdsOnDeviceConversion and suggest 1–3 seconds between
   initialization and connect. Verify actual SDK collection separately.
   The Google Install switch would cover **all users**. Keep it off
   until an approved event source and scope are ready.
3. For an authorized genuine first open enable only Install, check Tenjin
   receipt and outbound status, then Google View stats and Goals → Download.
   If Tenjin confirms delivery but Google still shows zero after processing,
   escalate with timestamps and redacted status. Check for an
   [automatically enabled secondary action](https://support.google.com/google-ads/answer/17086025?hl=en).
   Promote only one validated player source to Primary. Recheck the
   schedule and total spend limit before enabling a new pilot.

### Private Tenjin owner diagnostic

Use only with explicit device and sharing authorization. Generate the
[separate project](../../Attribution/TenjinOwner.yml) with
`xcodegen generate -s Attribution/TenjinOwner.yml -r . -p .` after
standard generation. This and TikTokOwner.yml produce the same private
project name. Use the matching spec and a clean output directory.
Debug iPhone only. Never archive, distribute or add to the public target.
Launch with `-disable-cloud-sync -store-name TenjinOwner`.

The [owner form](../../Attribution/TenjinOwner.swift) takes the existing
SDK key privately. No key in source, arguments or logs. Only Connect once
with authorized ATT can initialize Tenjin. Disable purchase and
subscription collection. The attempt flag prevents a second manual
connection. Keep the simulator idle and outside this workflow. Enable
TikTok Install alone for the immediate test, then save Off and verify
after refresh, including on failure. Tenjin Live Event Tool is limited
to registered test devices. An empty Postbacks Health error report
cannot establish delivery. Check TikTok's MMP status directly. Exclude
owner traffic from acquisition totals. Never reset the attempt flag or
reinstall to create more installs.

### Owner result, December 24 evening Pacific

Installed the signed private Debug 1.2.2 (20) on the authorized iPhone
14 Pro, with cloud sync disabled and a separate store. The standard
project excludes the SDK, owner source and ATT usage description.
Confirmed TikTok Install alone saved as one active postback, then saved
Off and confirmed Off again after refresh. No other callbacks enabled.

The developer saw no new dialog. The permission-gated attempt flag
was true and Tenjin recorded initialization and last connect at 8:47:05 pm
Pacific. Tenjin User Acquisition for **December 25 UTC** reported one
install under Organic and one active user. Exclude the owner from growth
and campaign results. No postback errors displayed. No timestamped
outbound receipt was available to match the local connect to the switch
window. TikTok Events Manager, Measurement Partner, **December 24 Pacific**
still showed Pending verification and no event data on refresh.

At the next requested review, check that original day and the current
MMP badge, then the dedicated picker if verified. Leave postbacks off.
[Tenjin’s troubleshooting guidance](https://tenjin.com/docs/tiktok-for-business-setup/)
describes 3–5 attributed installs for three consecutive days. The single
organic device event proves SDK ingestion only. No player deployment,
payment or ad activation followed this test.

### Dec 25 afternoon attribution audit

Check [Health](https://dashboard.tenjin.com/dashboard/health) before
each cost comparison, especially after adding Reddit groups. Match names
and advertiser first. Linked 14 new Trinket Reddit groups (R9–20, R22,
R23) with $17.25 displayed spend. Thirty days clear after confirmation.
Allow for backfill. Recheck the channel and campaign exports before
reporting a revised total. Never add the queue to an import manually.

Nov 25–Dec 25 UTC partial. All five channels connected. The $483.16
snapshot still lacked those new Reddit rows. The sole tracked install
was Organic, consistent with the private test. Exclude it. Apple Ads
reported one separate network install. Neither establishes paid player
attribution in Tenjin. Apple requires no outbound callback. Google,
TikTok, Meta and Reddit postbacks confirmed off.

Update Dec 25, 8:17 pm Pacific. Apple web storefronts in all 12 sampled
territories listed 1.2.3 with release time Dec 26 04:07 UTC. Lookup still
returned 1.2.1 at the first check. US 4 ratings, Brazil 1. T6 active at
$15.22, 1,868 impressions, 26 destination clicks and zero SKAN conversions
reported across both ads. The totals include pre-release traffic. Tenjin
had no Dec 26 UTC rows yet. Check after reporting lag. No player callbacks.

Before release,
Tenjin showed Verified, SKAN Features disabled/off and no SKAN rows.
Support was waiting for a teammate. Once 1.2.3 is public, check overlap
with a signed install campaign, then compare network and Apple SKAN
columns after the first reporting window. Look for first postbacks before
interpreting conversion values. A hidden value cannot disprove a purchase.
Keep [Apple campaign links](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links/)
for direct destinations. Allow 24 hours and a threshold of five per
metric. Keep tag-level and referrer figures separate.

### Ad account imports

Dec 24 Pacific. Verified one account each in [Tenjin Channels](https://dashboard.tenjin.com/dashboard/integrations)
for all five platforms. All five showed Connected and Attribution & Spend
in the app table. Apple requires no postbacks. The other four
showed Off despite generic setup banners. No player traffic, budget or
campaign changes.

The first Nov 24 to Dec 24 import showed $71.77 for Trinket. Both the
expanded app and direct channel reports showed only Apple Ads $36.74
and TikTok $10.27. Meta later appeared for the exact $24.76 gap. Install,
CPI and revenue fields were blank. Keep using platform reports until
the imports reconcile. Compare a completed date with the source dashboard in the same currency and time
zone. Do not interpret an empty import as zero cost or add imported cost
to native spend. Limit reporting to Trinket campaigns.

Under [Health](https://dashboard.tenjin.com/dashboard/health) linked
16 unassigned records to Trinket (7 Reddit, 3 TikTok, 6 Google).
The generic Reddit groups matched $12.38/28 clicks and $14.57/23.
Verified no unlinked rows across 30 days. The overview still showed
$71.77 immediately afterwards and $392.54 on refresh around 6:50 pm
Pacific. The direct Channel and Campaign CSVs then matched across all
five channels. The initial app breakdown lagged. Use the
[export check](../../Attribution/README.md#reconcile-tenjin-costs)
and [evening snapshot](LaunchAds.md#tenjin-spend-check). Keep native
reports for live decisions. Check Health again as R9 and the trailer
tests deliver.

- Reddit: authorized read-only ad reporting. Selected only the Trinket!
  advertiser and excluded Alchemy. Tenjin showed Active, Never Updated.
  Linked the app but the wizard explicitly says Reddit has no iOS
  postbacks yet. No tracking URLs applied to live ads. Do not assume
  the channel badge enables install optimization.
  [Reddit Business Tool Terms](https://business.reddithelp.com/s/article/Reddit-Business-Tool-Terms)
  prohibit using campaign data to build user profiles.
- Meta: granted business management for the current Trinket RPG business
  only, plus the required ad management and insights permissions. Selected
  the Trinket RPG advertiser for cost import. Active, Never Updated at setup.
  Linked the existing Trinket! Meta App ID after profile confirmation.
  Meta listed the app in development mode. Left re-engagement and event
  forwarding off and the optional AMM agreement unsigned.
  Use Meta’s account time zone for reconciliation.
- Google Ads: Trinket RPG only, including YouTube. Active, Never Updated
  at setup. Use the Google Ads account time zone for cost reconciliation.
  The reporting login alone does not create a Download conversion.
- Apple Ads: the authorized organization was added successfully. No
  conversion overrides. Tenjin advises up to four hours for aggregation.
- TikTok: matched the advertiser to the existing Events Manager account.
  Active, Never Updated at setup. The grant includes ad management.
  This is separate from the pending app verification above.

Complete one OAuth round trip at a time. Concurrent returns produced
`csrf_detected`. Restart from Channels and attach the intended ad
account from the saved login. Check Active separately from data freshness.

### SKAdNetwork access

Dec 24 Pacific. Ownership moved from Requested at 7:19 pm to Verified
by 7:55 pm after the support request and Verify Ownership. Analyze →
SKAdNetwork now selects Trinket! across all channels. Nov 24 to Dec 24
showed no conversion distribution or network install data. Configure still
displayed the disabled SKAN Features switch off. Verification does not
establish postback receipt, TikTok verification or an active SDK in the
public game. No endpoint or callback changes. Keep Apple's existing
StoreKit conversion writer (open 0/low, paid 1/high).
[Tenjin's Apple setup](https://tenjin.com/docs/skadnetwork-apple-ads/)
describes an optional endpoint. Do not repeat the ownership request.

### Tenjin support and prompt-free reporting

Dec 24 Pacific. Sent one signed-in support request for the 04:47:05 UTC
Dec 25 organic install. Intercom showed Waiting for a teammate and a
typical one-day reply. Requested the actual postback switch state at
processing time, delivery timestamp and redacted response or suppression
reason, plus clarification of the attributed-install guidance. Also asked
about SDK-free SKAN and AdAttributionKit copies on Free, dashboard access,
and what a restricted SDK still sends. Check that thread before another
request. Keep partner postbacks off. No human answer yet.

**1.2.3 implementation.** The [Apple report copy configuration](../../Attribution/README.md#tenjin-via-apple-report-copies)
sets the SKAdNetwork endpoint to Tenjin in the generated app plist.
The localized privacy policy names Tenjin starting in 1.2.3. No SDK,
tracking prompt, new conversion writer or AdAttributionKit copy endpoint.
Hold the SDK pending the support reply. Check the archived app and
App Store disclosures before submission. Tenjin showed Verified with
the disabled SKAN Features switch set to Off. Confirm SDK-free reporting
on Free and how Tenjin handles transport metadata. After release, check
for a winning postback from a qualifying campaign before claiming receipt.
[Apple supports prompt-free ad attribution](https://developer.apple.com/app-store/ad-attribution/).

**Limits.** [Tenjin’s SDK](https://tenjin.com/docs/mmp-sdk-ios/) requires
developer_device_id to record an event. Full opt-out stops requests.
[Apple permits vendor analytics](https://developer.apple.com/support/user-privacy-and-data-use/)
within the same provider, but cross-company device matching for advertising
measurement needs authorization. Fingerprinting is prohibited. Suppressing
IDFA alone does not establish compliance. Keep the SDK private unless the
actual data flow and regional consent requirements support the public use.
[Tenjin’s TikTok guide](https://tenjin.com/docs/skadnetwork-tiktok/) assumes
an SDK integration and a verified app. Receiving Apple copies alone has
no demonstrated path to completing TikTok verification or Google first_open.

### Combined 1.2.3 release

December 24 Pacific. Converted the unsubmitted 1.2.2 draft into 1.2.3
and preserved all nine localized release notes. Automatic release after
approval. Apple processed build 22 for Personal Testing. Submitted
the app alone and verified Waiting for Review on December 24 Pacific.
Apple confirmed Ready for Sale on Dec 25 Pacific. T6 was scheduled
through Dec 26 08:25 Pacific. Only eligible installs of build 22 or later
can send Apple copies to Tenjin. Verify actual distribution, spend overlap
and postbacks independently. Google first-open bidding remains separate.

Published the [App Privacy disclosures](https://developer.apple.com/app-store/app-privacy-details/).
Purchase History, Product Interaction and Advertising Data are unlinked,
for Analytics and Developer’s Advertising or Marketing, without tracking.
Signed archive and export for build 22 at `1419e8781` verified
production iCloud sync and the Tenjin SKAN destination. No ATT purpose
string or Tenjin, TikTok or Firebase SDK files appeared in the exported
app. The separate private owner build is unrelated to that upload.
Exclude owner events. Verify report receipt only after a qualifying
install of the distributed build.

The Linux push passed. The hosted Mac stalled waiting for idle after
companion confirmation. Qualified local iOS 26.2 checks passed in about
11 minutes with 1,829 package tests passed, one skipped and ten UI tests
passed, including new career, purchases and durable rewards. Stopped the
redundant GitHub retry after submission. The local result is independent
of the hosted timeout.

## Google

### December 24 evening import check

GA4 showed traffic within 48 hours on the Trinket iOS stream. Recent
events included first_open, session_start and user_engagement. The
first open was a permanent key event marked non-personalized. No active
developer filter. Treat all of this as developer evidence. Analytics
conversion management still returned zero events for the linked Ads
account. Google Ads All conversions, Status All, returned only YouTube
subscriptions and follow-on views. App-only setup locked Analytics on,
then required setup again and blocked Continue. No import or activation.

Check the [preview](../../Attribution/google-install-preview.js) for
hidden and enabled iOS partner actions too. The saved Ads Scripts copy
predates that change. [Google's partner import](https://support.google.com/google-ads/answer/17086025?hl=en)
can create secondary actions once events flow. Select a single install
source for bidding. The active Tenjin link alone supplies no player events.

### Next decision after the December 24 link

- [Google allows 24–48 hours](https://support.google.com/google-ads/answer/16559211?hl=en)
  for new links and key events to propagate. On the next requested review
  after the afternoon of Dec 26 Pacific, rerun the preview and check both
  conversion pickers. Confirm Ads Admin and Analytics Editor access.
  [DebugView](https://firebase.google.com/docs/analytics/debugview) proves
  receipt. Google does not promise that a debug event unlocks bidding.
- If the iOS first open appears, select it once under Download. Check
  bidding eligibility, campaign-specific goals and the missing-action
  warning. Recheck dates before enabling anything. The original G8
  window ends before the full propagation period. One $25 pilot can
  test delivery. Avoid splitting it or treating its CPI as stable.
  [Google’s 50× daily guidance](https://support.google.com/google-ads/answer/6167156?hl=en)
  is for target CPI planning, not a minimum for G8’s untargeted bid.
- If absent, check normal Analytics reports and developer filters before
  considering a consent-reviewed, non-debug pilot on a real device.
  Never manufacture first opens. [Reinstalls also count](https://support.google.com/analytics/answer/9234069?hl=en).
  Keep player builds unchanged pending review of processing, disclosures
  and regional consent requirements.
- At 4:03 pm Pacific on Dec 24 the preview still returned zero Firebase
  iOS or GA4 actions. G8 remains paused. Even after a successful import,
  [denied ad user data limits click-based bidding signals](https://support.google.com/analytics/answer/13802165).
  Do not treat imported first opens as attributed downloads.
- Google's [on-device event measurement](https://firebase.google.com/docs/tutorials/ads-ios-on-device-measurement)
  supports Analytics Core plus GoogleAdsOnDeviceConversion without IDFA,
  email or phone. [Google excludes the EEA, UK and Switzerland](https://support.google.com/google-ads/answer/12119136).
  In the Dec 24 [simulator comparison](../../Attribution/README.md#google-first-open),
  Firebase 13.3.0 plus GoogleAdsOnDeviceConversion 3.8.0 logged
  I-ACS023278 (linked), first_open and successful upload. No
  _psmvalue_gads appeared during the 48-second launch. I-ACS023307
  explicitly cited denied ad storage for first-party data. That warning
  does not explain the missing event-data signal. No confirmed benefit
  from the extra module. Keep the simpler diagnostic as the baseline.
  Both runs are developer traffic. Exclude them from campaign results.
- Keep the existing Apple writer. Google supports [manual SKAN setup](https://support.google.com/google-ads/answer/10384955?hl=en).
  Keep [modeled conversions](https://support.google.com/google-ads/answer/12442973)
  separate from Apple downloads and SKAN. Never sum these sources.

### Setup and diagnostic evidence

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

### Private owner connection

The developer authorized ATT on the developer's iPhone only. Keep the
public game prompt-free. [TikTok verification](https://ads.tiktok.com/resources/help/article/how-to-generate-a-tiktok-app-id?lang=en)
requires a real SDK event outside test mode. Acceptance of an owner
session and later eligibility for SKAN bidding are separate unknowns.

- Generate [the owner project](../../Attribution/TikTokOwner.yml) with
  `xcodegen generate -s Attribution/TikTokOwner.yml -r . -p .` after
  standard generation. Debug on the authorized physical iPhone only.
  Never distribute this build. It replaces the installed game because
  the bundle identifier must match. Confirm device and save scope first.
- Launch with `-disable-cloud-sync -store-name TikTokOwner`. Supply
  `TRINKET_TIKTOK_APP_ID` from Events Manager or enter the TikTok App ID
  manually. The developer enters the App Secret in the secure field on
  the phone. Never put it in chat, launch arguments, source or logs.
- Only an explicit Continue and authorized ATT status enable SDK startup.
  The SDK receives device identifiers and diagnostics. The only requested
  event is a genuine OwnerSession. Disable automatic tracking, purchases,
  install, launch, retention, enhanced postbacks and SDK SKAN updates.
  Do not count owner activity in any acquisition or revenue report.
- Check receipt and app status in Events Manager. Queuing is not proof
  of delivery. Do not manufacture installs. If verified, check dedicated
  install eligibility, SKAN support and budget before any delivery.
  Keep Apple's conversion writer in the public game. Restore the public
  app through an App Store update without deleting the player's data.

### Owner session, Dec 24 Pacific

- Installed private 1.2.2 (20) over 1.2.1 (21) with permission. Verified
  development signing, cloud sync off, and launched with a separate save.
  This is a local build unrelated to the TestFlight release candidate.
- The developer saw OwnerSession queued around 4:39 pm. The SDK's local
  event table recorded one insertion and zero outstanding rows. A drained
  queue can also mean a nonretryable [data error](https://github.com/tiktok/tiktok-business-ios-sdk/blob/2a3a35560c2c0547f74869c58160946e29c0932c/TikTokBusinessSDK/Core/TikTokRequestHandler.m#L534-L544).
  Do not infer verification from local delivery. Exclude the event from
  paid performance.
- Checked Dec 24 explicitly in Pacific time. Events Manager defaults to
  yesterday. No active diagnostics. At 4:45 pm the refreshed dedicated
  campaign picker still rejected Trinket as unverified. Exited with an
  inactive autosaved draft. At 4:49 pm both the SDK and app badges
  remained pending. No paid change. Check the badge and dedicated
  picker independently. Do not repeat the event to force verification.
- If accepted, prefer a single manual US 18+ iOS App Install ad group
  with TikTok placement only, the existing 32s Short and its disclosure,
  install optimization, Apple destination, automatic enhancements off.
  Keep the lifetime maximum at $25 including any platform allowance.
  Check T5 and the balance first. Avoid overlap, shared budget changes,
  payment and any switch that pauses other delivery. Check Apple first
  downloads separately. SDK verification alone does not prove that
  public SKAN installs are arriving.

### No-prompt evidence, Dec 24

- TikTok SDK collaborators [confirm installs can be reported without ATT
  authorization](https://github.com/tiktok/tiktok-business-ios-sdk/issues/23)
  and [describe probabilistic attribution without IDFA](https://github.com/tiktok/tiktok-business-ios-sdk/issues/59).
  Neither establishes exclusive use of Apple's aggregate attribution.
  [Apple permits AdAttributionKit without ATT](https://developer.apple.com/app-store/ad-attribution/)
  but prohibits device fingerprinting and requires permission for
  cross-company user or device linking for ad measurement.
- TikTok documents an app-level [Advanced Predictive Measurement switch](https://business-api.tiktok.com/portal/docs/advanced-predictive-measurement/v1.3).
  In Trinket's Events Manager settings the SDK was pending verification,
  SKAN showed 3.0, the 4.0 upgrade was disabled and no predictive switch
  was visible. Its state is unknown. Recheck before any integration.
  Disabling that feature alone would not establish SKAN-only operation.
- [Issue 76](https://github.com/tiktok/tiktok-business-ios-sdk/issues/76)
  raises a separate concern. Reviewed 1.7.2 source. The package omits
  the root privacy manifest from its SwiftPM targets. The [startup request](https://github.com/tiktok/tiktok-business-ios-sdk/blob/2a3a35560c2c0547f74869c58160946e29c0932c/TikTokBusinessSDK/Core/TikTokRequestHandler.m#L843-L866)
  includes [boot time and prior values](https://github.com/tiktok/tiktok-business-ios-sdk/blob/2a3a35560c2c0547f74869c58160946e29c0932c/TikTokBusinessSDK/Core/TikTokDebugInfo.m#L19-L57).
  This is source evidence, not proof of backend matching or an App Review
  ruling. Check for a corrected SDK and a documented restriction on
  matching before shipping. A simulator inspection alone cannot prove
  server-side behavior.
- Dec 24, 4:13 pm Pacific. Isolated simulator, stock SDK 1.7.2 with
  placeholder credentials. Enabled debug and Limited Data Use, disabled
  launch, retention, purchases, enhanced postbacks and SDK SKAN. Called
  only local request builders without starting SDK reporting. ATT stayed
  undetermined. No nonzero IDFA. Event device fields included nonempty
  IDFV and IP strings. The startup builder populated boot time and the
  user builder returned an anonymous ID. Recorded presence only. This
  does not establish a public IP, transmission or backend matching.
  No TikTok verification event. Events Manager still showed pending
  verification at 4:03 pm. Keep this SDK outside the player build.

### Current fallback

Keep T5 on the app destination. [Landing Page View](https://ads.tiktok.com/resources/help/article/landing-page-view?redirected=2)
measures websites or Instant Pages. It cannot confirm App Store arrival.
Where a campaign token survives the native handoff, use it to compare
spend with Apple first downloads. Otherwise compare iPhone US TikTok
referrals and sheet views over non-overlapping windows, labeled directional.
[Apple’s dashboard](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links)
requires five distinct first downloaders for a campaign and a minimum
of five per displayed metric. Missing rows are unknown, not zero.

Rechecked Dec 24. The setup dialog offered only TikTok SDK and a mobile
measurement partner. No Events API option appeared. The account reported
no events. The SDK’s [Limited Data Use flag](https://github.com/tiktok/tiktok-business-ios-sdk/blob/2a3a35560c2c0547f74869c58160946e29c0932c/TikTokBusinessSDK/Core/TikTokRequestHandler.m#L370-L393)
adds a field to the event after the anonymous ID is included. It does
not strip identifiers. TikTok [describes this feature](https://ads.tiktok.com/business/en-GB/blog/privacy-updates-improved-data-control-transparency-tools)
for specific US state opt-outs. No verified global no-matching mode.


Before the switch to Tenjin, Events Manager showed TikTok SDK pending verification.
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
