# Scripts

Entry points for Trinket's generated project, verification, asset, and release tooling. The scripts and checked-in configuration are authoritative;
the linked guides explain routing and operating policy.

Runnable commands live directly under `Scripts/`. Imported Python helpers live
under `internal/` (including content, diagnostics, and performance owners);
the trigger-family schema stays with its content parser. `lib/` owns sourced shell
helpers, `config/` owns shared configuration, and `Tests/` owns script regressions.

## Everyday workflow

Follow [AGENTS.md](../AGENTS.md#workspace-and-workflow) for the implementation workflow.
Read-only investigations need no worktree. Use `rg`, file reads and Git diffs for
navigation; optional retrieval helpers document their interfaces through `--help`.

[Verification](../Docs/Platform/Verification.md#confidence-ladder) owns check selection
and evidence requirements. [Development](../Docs/Platform/Development.md#isolated-chat-workflow)
owns integration recovery and cleanup.

## Commands by task

| Task | Focused reference |
|---|---|
| Development | [Generation, builds, discovery, and simulator/device launch](Reference.md#development) |
| Verification | [Package tests, UI checks, handoff, and gates](Reference.md#verification) |
| Localization | `python3 Scripts/localization.py run` (separate translation/review), `job` (manual), `check` — [agent workflow](../Docs/Platform/Localization.md) |
| Assets | [Artwork and media preparation](Reference.md#assets) |
| TestFlight | `./Scripts/testflight.sh` — [one-time setup and recovery](../Docs/Platform/Release.md#local-testflight-deployment) |
| Release | [Release and deploy verification](Reference.md#release) |
| Automated playthroughs | [Manual careers, replay, and comparison](Reference.md#headless-playthroughs) |
| Diagnostics | [Failures, timings, performance, and cleanup](Reference.md#diagnostics) |
| Tooling maintenance | [Internal helpers](Reference.md#internal-helpers) and [toolchain requirements](Reference.md#toolchain-ladder) |

## Marketing reports

Start with `python3 Scripts/marketing.py`. Look up one campaign or dated export
before reading plan histories. For live reads use `node Scripts/marketing-live.mjs`
with one of these arguments.

| Arguments | Output |
| --- | --- |
| `store` | Two recent iOS versions and counts by latest custom page review state. Add `--match waiting` for names. Approval alone does not establish visibility. |
| `downloads` | Latest processing batch of [App Downloads Standard](https://developer.apple.com/documentation/appstoreconnectapi/downloading-analytics-reports). Activity dates can overlap older batches. Never sum batches. |
| `status` | Check ad settings locally without sending requests. |
| `all 2026-12-21 2026-12-25` | Tenjin paid channels for inclusive UTC dates. Omit the end for one day. |
| `reddit 2026-12-25 --match R28` | Filter campaign delivery within one network. |
| `tenjin 2026-12-25 --group country --daily` | Group by channel, country, campaign or creative. Creative data can be incomplete. |
| `tenjin 2026-12-25 --group skan-apple` | Apple postbacks. Query `skan-network` separately. Never sum the two sources. |
| `tenjin 2026-12-25 --group skan-apple-events` | Break down first downloads and redownloads by channel and fine conversion value. Only `skan-network-events` requests campaigns. Compare separately. Value 1 signals a paid unlock. Hidden values and empty reports cannot establish zero purchases. |

Store reads use the local TestFlight key and existing ongoing analytics request.

[Tenjin reporting](https://api-docs.tenjin.com/reporting-metrics-api) is the
default for all five networks when `~/.config/trinket/tenjin-token` (mode 600)
or `TRINKET_TENJIN_TOKEN` is available. Tokens inherit the user's role. Use
only reporting GETs. Reports select Trinket iOS, omit Organic, and preserve
missing values as `?`. Use `--match` and `--offset` after fetching all API
pages. Check [Health](https://dashboard.tenjin.com/dashboard/health) for
unlinked spend. Imports lag. Confirm current delivery and changes at source.
Keep network installs, Tenjin installs, SKAN and Apple downloads separate.
A reported zero can reflect unavailable measurement.

Optional direct ad reads (`--direct` or no Tenjin configured) require
separate OAuth access. Use an already authorized read token
in `TRINKET_<NETWORK>_TOKEN` and the numeric account ID in
`TRINKET_<NETWORK>_ACCOUNT` (uppercase network, no separators or prefixes).
Alternatively use a private `~/.config/trinket/marketing.json` (mode 600),
keyed by lowercase network with uppercase string settings like `ACCOUNT` and
`TOKEN`. Environment overrides file. Refresh expired tokens outside the tool.
Keep credentials out of chat, command arguments, logs and Git.

- [apple](https://developer.apple.com/documentation/apple-ads-platform-api/access-overview) uses Apple Ads Platform ad account access.
- [google](https://developers.google.com/google-ads/api/docs/api-policy/access-levels) also needs `DEVELOPER_TOKEN` with production access and optionally `MANAGER` for manager login.
- [meta](https://developers.facebook.com/docs/marketing-api/insights/) needs `ads_read` and `VERSION` set to the app's Graph version (such as `v24.0`).
- [reddit](https://ads-api.reddit.com/docs/v3/) needs ads reporting access. Campaign rows use IDs and UTC dates.
- [tiktok](https://business-api.tiktok.com/portal/docs/) uses an authorized Business API advertiser token for auction reporting.

Direct summaries show spend and traffic only. Other networks
use account dates. Check reporting lag. A missing result is unknown. Use
`--match text` or `--offset 5` within the first API page. If marked partial,
use a full export for coverage. For remaining dashboard checks, filter within
the browser before returning results. Avoid repeated page trees and full logs.

### Top-five review

1. Keep up to five proven edits and up to five finalists under review. Start with
   fewer if needed. Keep a separate queue of new challengers. Archive
   losing files and IDs for reporting. Never recycle them unchanged.
   Obtain owner approval for each script before recording new narration
   or capturing gameplay. Include the exact lines and visible payoff.
2. Run parallel, fixed-end short video tests with one ad per lifetime
   budget. Start at the lowest accepted amount of at least $10 per test.
   Use the platform minimum when higher.
   Aim for $10 to $25. Record actual limits and any minimum change.
   Count controls in the total. Never auto-recharge or assume unused caps
   are fresh credit. Reconcile the batch limit before funding any repeat.
   After duplication, verify each file, store destination, disclosure, audio,
   CTA and end date. Disable budget sharing, spending outside selected
   placements and automatic media edits. Check published IDs and lifetime
   limits against the plan by export or readback before counting delivery.
3. Run `python3 Scripts/creative_trials.py FILE.csv` on one round.
   Get the CSV header with `python3 Scripts/creative_trials.py --header`.
   Keep a row per platform and placement ID,
   a common control creative per matched cohort and one settings description
   per row. Record cumulative spend and counts once, leave missing data blank.
   Use USD for cap, minimum and spend. Enter the creative name of the
   reference edit in every control cell, including its own. Give settings
   variants distinct names and count their parent once in the final five.
   Use held for starts reaching the milestone, clicks for destination clicks
   and first for attributed first downloads. Compare spend per click and
   spend per first download alongside the script's rankings.
   Match audience, app destination, dates, placement, objective and age.
   Put the milestone and comparison name in cohort. Avoid competing duplicate groups.
4. Rank by matched Apple first downloads per dollar whenever they exist.
   Until then, screen by retained views per start at the same milestone within a
   network. Watch time compares openings and never justifies a renewal alone.
   Compare click and install goals separately. Before renewing click ads,
   check App referrer / Product page in `Attribution/measurement.py`. Use Video Insights to locate drop-offs and clicks. Check destination CTR with
   `--metric clicks`, CPC, then `--metric downloads` for mature, directly
   matched first downloads only. Use `mature=yes` after lag. Never divide
   pooled store counts among ads or combine Apple copies with network claims.
   Purchases and proceeds guide larger decisions after enough time.
5. Default evidence floors are 300 starts, 500 impressions or 20 matched
   clicks with five mature downloads. These are adjustable screening choices.
   Rank within each cohort by the lower end of a Wilson interval, which
   discounts small samples. For downloads the score estimates downloads
   per dollar. Treat these as screening estimates. Missing or sparse results
   stay on hold without new money. Review close calls against the control.
   Favor replicated results and credible lower acquisition costs. Choose
   up to five unique edits overall using within-network ranks and evidence.
   Do not pool incompatible rates. Pause non-winners, including old controls.
6. Give each retained winner one fresh minimum run on networks where it
   performed well. No automatic increases. Log cap, end, IDs and actual
   results. Fill challenger slots by changing one part of a winner, such as
   hero, companion, item, Homestead node, boss, timing or song entrance.
   Show the real consequence. Preserve the game's soundtrack and disclosures.
7. Keep a settings backlog. Compare one toggle on identical footage with
   matched delivery. Start with CTA enhancement, a manual display card,
   Spark identity and placement. Test automation over a long enough window.
   Adopt replicated gains on compatible tests, record exceptions and retest
   if downloads worsen. Never infer a setting win from mixed audiences.
   Check Trends for ideas that work with real game footage. Preview Auto-fix
   for specific defects and recheck the result. Test Smart Creative combinations,
   fatigue detection and refresh separately from individual edits. Require
   asset-level reporting before crediting a particular cut.
   Use separate Apple tags when available and prefer native store sheets.
8. Check the destination, device, dates, budget and saved state before
   enabling. For every copy and new ad, match the selected files and audio
   to the approved masters. On TikTok enable CTA enhancement where offered.
   Leave all other enhancements off, including generated ad cards and
   Music refresh. Disable Related media on Meta. Check for added music,
   translation, dubbing, quality changes and crops. Inspect both sound and
   picture. Document any uncertainty about what viewers actually received.
   Preview every placement for covered gameplay, labels and CTA. Reopen
   after submission and record saved settings separately from actual delivery.
   Label every clip as made with AI. After replacing a TikTok asset, select
   that file in the disclosure dialog and verify the preview label again.

At the end of each round, record the date, source, reporting window,
parent edit, hypothesis, outcome, decision and next change in the private
log. Check delayed results again before the next funding decision. Carry
incumbents forward for comparison. Repeat with new challengers in parallel,
scaling to dozens of small tests as budget and audience allow. Keep a
single top five across platforms. A platform rank alone never earns funding.
Count each repeat and challenger against the authorized total. Keep fixed
end dates, never use open-ended daily budgets and seek approval above $25
per test or beyond the funded batch.

## Script regression ownership

Use the three questions in [Testing.md](../Docs/Platform/Testing.md#coverage-decision-new-and-changed-behavior)
for script-test additions and retirement.

[script-regressions.tsv](config/script-regressions.tsv) maps each repository-relative
input file or glob to comma-separated test suite basenames. Keep one row per input;
list every Python and shell suite that consumes it, including shared fixture inputs.
The selector combines exact matches with every matching glob and validates the
registry without importing test modules. It rejects literal directories, duplicate
inputs, and malformed suite names.
List direct inputs even when a shared source already takes the full-suite route.
Explicit full-suite exceptions remain in `script_test_selection.py`; changing the
registry itself runs the full suite. Unknown script and infrastructure inputs fall
back to the full suite. Unrelated product paths use their own gates unless claimed
in the registry. Ownership regressions reject unaccounted leaves, missing consumers,
and malformed metadata. Direct edits to a test module select that module.

Python workers use `script_test_execution.py` to require at least one successful
test or subtest per selected module. Empty or entirely skipped modules fail rather
than providing false coverage. Individual unavailable cases can still skip within
an executing module.

## Player coverage automation

`player-coverage.sh compact|tablet26|tablet|duo|soak` owns native settings profiles
on iOS and iPadOS 26 and 27, and weekly functional soak/recovery. Optional
`reward-return` and `rotation` selectors run their individual XCTest journeys. It is CI-owned and respects the heavy-local policy.
[Player coverage](../Docs/Platform/PlayerCoverage.md) owns scenarios, cadence,
explicit profile prerequisites, and evidence limitations. UI membership is authored
in `config/ui-tests.tsv`; Profiles and Soak stay outside routine FullUI.
`ci-ui-profile.py prepare` selects a compatible installed iOS 26+ runtime without
a download. `ci-test-capability.py` records unavailable coverage separately from
real test failures for hosted portfolios. Those functional
methods have five-minute deadlines; native profiles and Soak retain their own limits.
