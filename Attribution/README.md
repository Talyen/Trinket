# Apple acquisition reporting

## Before spending

Run `python3 Attribution/measurement.py` from the checkout. Pass an export
folder for offline Apple results only. Check which releases actually received
downloads. [Installation](https://developer.apple.com/documentation/analytics-reports/app-installs)
and session counts cover sharing users and can include repeat activity.
Do not use these samples as the cost denominator. Only add versions to
`COPY_VERSIONS` after checking the archived report destination.

- For direct App Store tests run `node Scripts/marketing-live.mjs links 'URL1' 'URL2'`
  on the original tagged destinations. Check the saved mobile path too.
  Give each independent audience or page test one fresh token. Pool creatives
  when volume is limited. [Apple](https://developer.apple.com/help/app-store-connect-analytics/acquisition/campaign-links)
  credits first downloads within 24 hours and applies reporting thresholds.
  Compare Apple Metrics campaigns and custom pages separately. Require a
  matched cost window, first downloads and a later purchase check before scaling.
- Use Apple Ads New Downloads, separating tap and view. For Google trailer
  tests use Apple tags and pages. For Google app ads separate observed SKAN
  from redistributed values. Keep the Google schema aligned with StoreKit.
  Its export switch also enables SDK writing if a compatible SDK is installed.
- For TikTok and Meta require a signed app promotion path and an isolated
  result before another expansion. Keep TikTok's direct schema stable.
  [Reddit](https://business.reddithelp.com/articles/Knowledge/app-install-ads)
  requires partner events for optimization. Tagged traffic tests can measure
  downloads independently but do not train its install bidding.
- Use Tenjin for spend and separate Apple and network
  reports. Never infer a missed sale from hidden values. Do not enable the
  [SDK schema upload](https://tenjin.com/docs/upload-conversion-value-schema/)
  or callbacks in this configuration. The [SDK](https://github.com/tenjin/tenjin-ios-sdk)
  needs a vendor identifier for event processing. Keep private pilots isolated.

## Default path without hosting

Run from the checkout. The first command uses the existing local TestFlight
API key and sales vendor number for read-only requests. It downloads the last
seven completed sales dates and eight recent Analytics processing dates into a
new private directory outside Git. The other commands work offline. No npm
install is needed for this workflow. To reuse earlier exports, set EXPORTS to
that directory instead.

```sh
EXPORTS=$(node Attribution/fetch.mjs) || exit 1
python3 Attribution/apple.py "$EXPORTS" --country US --scope detailed > "$EXPORTS/detailed.csv"
python3 Attribution/apple.py "$EXPORTS" --country US --scope standard > "$EXPORTS/standard.csv"
python3 Attribution/apple.py "$EXPORTS" --sales > "$EXPORTS/sales.csv"
```

The export helper names daily segments `number-YYYY-MM-DD-part.tsv` by
processing date, starting at part 0. Include every segment. First downloads
use 3/4, installations and deletions 5/6, sessions 7/8, purchases 12/13 and page views 14/15 (standard/detailed).
The latest revision for each event date replaces earlier revisions.
Do not add the scopes. Repeated views, suppressed cells, daily noise
and 24-hour campaign windows prevent a click-to-install reconciliation.
A blank campaign remains unassigned. Use the purchase cohort column to
distinguish download day from transaction day. Headers for missing reports
do not imply zero sales. Keep sales files (`salesYYYY-MM-DD.tsv` or `salesDD`)
and results outside Git. The separate Pacific sales ledger includes
refund adjustments and uses per-unit proceeds, not retail price.

## Tenjin via Apple report copies

Tenjin confirmed receipt of two TikTok SKAdNetwork copies from Apple on
December 27 without an SDK on the free plan. Query Apple copies by channel
and conversion value. Campaign grouping loses the app and channel in this
feed. Read network campaign reports separately.

Version 1.2.3 added the SKAdNetwork destination. Version 1.2.6 and later
also request [AdAttributionKit copies](https://developer.apple.com/documentation/adattributionkit/configuring-an-advertised-app).
Tenjin confirmed it accepts both protocols at this origin but has not
confirmed AdAttributionKit dashboard visibility. Both are string properties
under `targets.Trinket.info.properties` in `project.yml`.

```yaml
NSAdvertisingAttributionReportEndpoint: https://tenjin-skan.com
AttributionCopyEndpoint: https://tenjin-skan.com
```

Keep [AcquisitionConversion](../Packages/TrinketAppState/Sources/TrinketAppState/Purchases/AcquisitionConversion.swift)
as the only writer. First open uses 0/low and a verified new paid unlock
uses 1/high. It calls both frameworks, because Apple's
[bridge](https://developer.apple.com/documentation/adattributionkit/adattributionkit-skadnetwork-interoperability)
from SKAdNetwork mirrors only the fine value. Apple controls eligibility, delay and suppression. An omitted
value is unknown. No SDK key, Tenjin connect call, advertising ID, account
callback, custom server or second conversion writer is needed to configure
this Apple destination.

Before rollout, check retention with Tenjin and reconcile [privacy disclosures](https://developer.apple.com/app-store/app-privacy-details/)
with the [localized policy](../Website/privacy.html).
Inspect the archived app's Info.plist and privacy report. Verify the
SKAN origin, no tracking purpose string, no partner SDK and a single
conversion writer. After distribution, check a qualifying campaign in
Analyze → SKAdNetwork by channel and conversion window. Reconcile first
postbacks with Apple totals separately. Keep developer traffic out of
results. Do not use organic first opens to validate ad attribution.
Remove both keys and regenerate for a rollback build. Disabling Tenjin’s
outgoing callbacks cannot recall an endpoint in installed copies.
See the [current measurement policy](../Docs/Plans/LaunchMarketing.md#ad-rules).

## Optional signed reports, disconnected

The self-hosted receiver remains disconnected. Version 1.2.3 uses
Tenjin for SKAN copies. The game updates Apple conversion values
without a network SDK.
The local handler is for future use on a commercial-capable host only.

```sh
cd Attribution
npm ci --ignore-scripts
npm test
```

The Node handler in `server.mjs` expects raw POST streams at both exact
paths in `receiver.mjs`. A future Vercel deployment requires a dedicated
private Blob store, no request body logging and direct function routes.
[Rewrites](https://vercel.com/docs/routing/rewrites) cannot target
reserved well-known paths as incoming aliases. Test both trailing-slash
URLs over public HTTPS without redirects or login. Verify Apple's domain
normalization, host log retention, deletion policy and disclosures before
activation. Never use the GitHub Pages domain for POST requests.
Only when deliberately replacing Tenjin, set [AttributionCopyEndpoint](https://developer.apple.com/documentation/adattributionkit/configuring-an-advertised-app)
and [NSAdvertisingAttributionReportEndpoint](https://developer.apple.com/documentation/bundleresources/information-property-list/nsadvertisingattributionreportendpoint)
to the validated HTTPS origin in project.yml and regenerate.

Only production signatures, winning attributions and Trinket downloads
or redownloads are eligible. Supports AdAttributionKit and SKAN 3/4.
Private records use the report ID digest as a retry key. No full payload,
user profile, IP field or advertising ID is stored by this handler.
Run `npm run report` with the dedicated store credential supplied privately
through the environment. No public read endpoint exists. First reports
represent attributed downloads. Later windows do not represent new installs.
Conversion hints are outside Apple's signature. Never total hints across
windows as unique purchases, join people across reports, infer sale dates
from receipt dates or add postbacks to App Store Connect results.

## Click to first download

At each requested review, isolate the devices eligible for the test. For
the US iPhone trailer arms run both commands and keep the filenames distinct.

```sh
for scope in standard detailed; do
  python3 Attribution/apple.py "$EXPORTS" --device iPhone --scope "$scope" > "$EXPORTS/iphone-$scope.csv"
done
```

Compare the same territory, date, device and destination. Standard gives the
overall surface counts. Detailed shows available campaigns and referrers.
Use hourly platform destination clicks and spend aligned to UTC where available.
Do not divide all-device spend by phone-only downloads. Views may repeat.
Report missing campaign downloads as unknown. Exclude unmatched days.

## Apple Metrics in the private ad dashboard

Export Product Page Views, First-Time Downloads and In-App Purchases
from App Store Connect Analytics → Metrics → See More. Use all territories
and identical dates. Keep the original CSV names. Place By Campaign in
the report root. Put By App Referrer in `app-referrer/`, By Web Referrer
in `web-referrer/` and By Product Page in `product-page/`. Check each
breakdown before saving because the filenames omit it. Keep one file per
metric per folder. Omit unavailable metrics. The dashboard shows daily
observations even when suppressed days prevent a full-period total.

With the existing private network reconciliation, US detail and disjoint
Reddit exports, refresh the gallery outside Git using
`python3 -B Scripts/AdReview/performance.py "$EXPORTS" --reddit reddit-01.csv --period "$WINDOW" --output "$GALLERY"`.
Use the actual Reddit filenames and state each source window in WINDOW.
Compare referrers against their own baseline. They mix paid and unpaid
traffic and overlap campaign tags and custom pages. Never allocate their
purchases to a specific ad. Use the separate sales ledger for proceeds.

## Daily cohort check

Use the last reviewed UTC event date common to purchase and download exports.
Keep the rolling directories. One refresh alone cannot cover 30 days.

```sh
python3 -B Attribution/cohorts.py ~/.local/share/trinket/launch-reporting/apple-* \
  --through 2026-12-23 > "$EXPORTS/cohorts.csv"
```

Replace the sample cutoff each run. The standard report groups by source and
download day, excluding flagged preorders. It counts the download date as
day one. The 7, 14 and 30 day rows overlap. Never sum them. Identical processing
segments count once. Resolve conflicting exports before comparing results.
Check the archive for missing days and later revisions. Elapsed describes
calendar age only. Unknown means no matching observation. Purchase units
can include adjustments and are neither unique payers nor linked to individual
first downloads. Inspect detailed exports separately for campaign evidence.

## Google first open

For a private Release configuration check, use the same ignored plist as
below and run `xcodegen generate -s Attribution/FirstOpenCandidate.yml -r . -p .`
from the repo root. This replaces the diagnostic project. Regenerate with
FirstOpen.yml to return to simulator diagnostics. Building sends no events.
The Release scheme disables cloud sync and debug reporting. Only on an
explicitly authorized developer test device, add `-TrinketMeasureFirstOpen`
alongside `-FIRDebugDisabled` to enable ordinary Analytics delivery. This
can affect production counts and sends automatic events beyond first open.
Check Analytics ingestion, Google Ads event availability and attributed
installs separately. A developer open cannot prove paid attribution.
Review disclosures, consent and data use before any player rollout.


Use the isolated diagnostic only for development. The ordinary project
includes no Firebase dependency. The diagnostic project uses
[FirebaseAnalyticsCore](https://firebase.google.com/docs/analytics/ios/configure-data-collection)
without AdSupport, disables IDFV, screen reporting, proxying and Google’s
SKAdNetwork registration. The [consent defaults](https://developers.google.com/tag-platform/security/guides/app-consent)
allow analytics storage on isolated test installations only. Ad storage, ad user
data and personalization are denied. No custom events, developer-assigned
user IDs or ATT request. Firebase creates installation identifiers and
sends automatic events to the linked property. Never distribute this project.

1. From the repo root, put the official Trinket Apple configuration in
   ignored `Attribution/Local/GoogleService-Info.plist`. Check the bundle ID
   matches `com.ryanmcintire.Trinket`. Never commit that file.
2. Run the commands below with the pinned XcodeGen. Select the Trinket
   scheme in TrinketFirstOpen.xcodeproj, Debug, on an isolated simulator.
   Use normal simulator signing for keychain access. The scheme sets
   `-FIRDebugEnabled` and `-FIRAnalyticsDebugEnabled`. Without the first
   flag the delegate skips Firebase configuration. Use a fresh simulator
   without player data. An update may not generate a first open.

```sh
./Scripts/generate.sh
xcodegen generate -s Attribution/FirstOpen.yml -r . -p .
```

3. Inspect the SDK log and [DebugView](https://firebase.google.com/docs/analytics/debugview).
   A local event does not prove upload, attribution or bidding. Exclude
   developer activity from reports. Debug traffic can appear in exports.
4. Before a player build, audit automatic data, regional requirements,
   App Privacy and website disclosures. After genuine activity appears,
   [import the iOS first_open event](https://support.google.com/google-ads/answer/16559211)
   under Download once. Check the campaign's bidding warning clears and verify
   attributed results separately. Keep first opens distinct from Apple's
   first downloads. A reinstall can cause a new first open.

For the optional on-device measurement comparison, substitute
`Attribution/OnDevice.yml` in the XcodeGen command. This generates the
same diagnostic project with GoogleAdsOnDeviceConversion linked. Use
a separate clean simulator with the same privacy settings. Check for
[I-ACS023278 and _psmvalue_gads](https://firebase.google.com/docs/tutorials/ads-ios-on-device-measurement-event-data/step-2).
Record only presence, never the property value. This checks SDK behavior.
Check conversion availability separately in Ads.

## Reconcile Tenjin costs

From Analyze → User Acquisition, select Trinket iOS and the same USD
period, countries and channels for both CSVs. Group by Channel for the
first export, then Campaign for the second. Include Spend, Installs,
Network Impressions, Network Clicks and Network Installs. Save outside Git.

```sh
python3 -B Attribution/tenjin.py "$EXPORTS/channels.csv" "$EXPORTS/campaigns.csv" > "$EXPORTS/reconciled.csv"
```

The CSVs omit the reporting dates. Check the filters before exporting.
The command rejects missing columns, mixed apps, duplicate channel totals
and mismatched cost totals. Use one output level at a time. Keep repeated
ad group names separate. A blank field stays unknown. A network zero can
also mean the campaign cannot measure installs. Check the platform before
acting. Neither field is Apple first downloads. Compare network click costs
within the same objective and platform. Prefer the native dashboard for
current spend. If a channel is missing, check Diagnose → Health first.

## Tenjin simulator pilot

The standard project has no Tenjin dependency. Generate the opt-in variant
after normal project generation with the pinned XcodeGen:

```sh
mkdir -p Attribution/Local
xcodegen generate -s Attribution/Tenjin.yml -r . -p .
```

Use the Trinket scheme in TrinketTenjin.xcodeproj, Debug simulator only.
Register the simulator's current vendor ID under Apps → Trinket! → Integrate
SDK → Test device → IDFV. Confirm the sandbox registration before setting
`TRINKET_TENJIN_TEST_IDFV` and `TRINKET_TENJIN_SDK_KEY` in the private
launch environment. Use the app SDK key, never the reporting API key. Keep
both values out of shared schemes, logs and source control. A missing key
or mismatched vendor ID skips initialization. Registration is a server
setting and must be checked again if the simulator or account changes.

Confirm a sandbox open in Tenjin and unchanged ATT status. The allowlist
requests only the required vendor ID among optional device parameters.
It cannot suppress transport metadata or guarantee partner-side behavior.
No purchase observer, user ID, advertising consent, channel callback or
conversion update is added by this pilot. The game owns Apple conversion
values. Private measurement builds are [on hold](../Docs/Plans/LaunchMarketing.md#ad-rules).
