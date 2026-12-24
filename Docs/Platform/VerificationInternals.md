# Verification implementation

Hosted execution, qualification, caching, and gate composition. Ordinary agent
work uses [Verification](Verification.md#confidence-ladder); read this document
when changing or diagnosing the verification machinery.

## Native pure-logic qualification

Ordinary pushes and standard manual CI run portable `BattleEngine`, `TrinketCore`
and `TrinketContent` tests natively. Known compiler entries may retain a smaller
native set; newly installed compilers use the portable default. Persistence and
State verify saves and AppState on available iOS simulators, and Smoke exercises
the app. Native execution must complete every discovered function and parameterized
case without skips or issues. DesignSystem color and contrast checks stay on iOS.

Weekly CI and the explicit `qualification` diagnostic compare iOS and native execution.
Native comparators run in separate 25-minute hosted jobs,
with three minutes reserved for diagnostics. The iOS lane transfers compact
successful execution proof bound to repository, commit, run, attempt, package and
selected Xcode identity; missing, incomplete or mismatched proof fails comparison.
When an unpinned job selects a different Xcode during a runner image rollout,
the native job verifies the producer's scope and reruns that package on iOS
with its own Xcode before comparing. Both proofs remain available for diagnosis.
Retain a complete comparator proof even if another package in its shard fails.
Unrelated unit failures do not skip requested parity; those unit failures still fail
`CI OK` independently.
Partial reruns must include the producing iOS lanes as well as native comparators;
an earlier attempt's proof cannot qualify a new attempt.
Requested parity remains part of `CI OK`. Standard checks reused by an ordinary
manual follow-up do not request a new comparator; `qualification` runs bypass that reuse. The manual
`qualification` scope runs only those three native/iOS comparator lanes; it does not
establish app, UI, Release, or other-package proof. Qualification mismatches fail
the run. Structured proof uses the versioned
[Swift Testing event stream](https://github.com/swiftlang/swift-testing/blob/main/Documentation/ABI/JSON.md),
not console glyphs or an incidental terminal-summary format. Cancellations,
unregistered test cases, and missing or repeated non-parameterized cases cannot
establish completed native execution.

## Execution deadlines

CI checks first-launch component readiness for the selected Xcode before using
its SDKs. Missing components install with a three-minute bound and must pass the
readiness check afterward. Runtime preparation starts that Xcode's Device Hub
(or Simulator) in the background after preparing its dyld cache, retaining a
device-service client for the job. Local invocations never install components or
open apps through this CI path. Qualified release journeys use the same runtime
preparation action and isolated simulator ownership as functional CI.

Standard build, package, UI, asset, and unsigned Release jobs record an absolute
execution deadline in their first step, reserving three minutes before the GitHub
job timeout for diagnostic classification and upload. The shorter generation/style
gate reserves two minutes. The command supervisor includes simulator
preparation and serial package work; per-command Xcode watchdogs also cap themselves
against the remaining deadline, preserving a short manifest-finalization allowance.
CI allows five minutes for its selected device to boot (local default: 150 seconds).
Adaptive CI attempts that device once and retains a capability gap if boot fails;
it does not repeatedly erase a runtime or remount host images. `bootstatus -b`
owns readiness, using Apple's exit status instead of interpreting console status
numbers. XCTest establishes the actual launch session; no global inventory query
follows boot. Local recovery retains its existing attempts.
Nested CI wrappers reuse a successful preparation only while the same run,
managed lease, device, requested runtime/profile and toolchain identity remain
unchanged. They recheck `bootstatus -b` without repeating global runtime inventory;
XCTest still checks the actual guest build. Explicit re-preparation, changed
identities, missing leases and local runs retain full validation.
Hosted test workloads on disposable GitHub runners use VM disposal for guest
lifetime instead of shared-Mac process inventory, orphan cleanup, preview cleanup
and output-age housekeeping. They skip the detached local simulator watcher.
Hosted package jobs compile one generic simulator package at a time with two
build workers before boot. They run the stamped products without rebuilding,
disable parallel simulator destinations and retain separate purchase and
remaining State test invocations. The disposable runner shortcut
requires both the hosted-runner identity and workload opt-in. Local and
self-hosted ownership checks remain active. A proven pre-test process-inventory timeout in
other environments stops the affected scope with a capability gap.
`ci-test-capability.py` preserves failures and records proven simulator infrastructure
as unavailable coverage. Assertions, compiler failures and unknown errors remain
fatal; a gap is never passed test evidence. Supervisors terminate only
their own process groups; existing simulator guest/lease cleanup remains in force.

Build/smoke jobs allow 40 minutes. Exhaustive UI runs independently with a
55-minute job limit and a 40-minute batch watchdog; compilation and smoke cannot
consume that batch allowance. Ordinary FullUI captures English plus one rotating
localization configuration, retaining every deferred selector as a coverage gap.
Dispatch with `full-localization=true` for the complete diagnostic matrix.
Routine XCTest teardown releases its app proxy; the next `launch()` replaces the
existing app; managed host cleanup still owns remaining XCTest guests. Explicit lifecycle
termination tests retain their shutdown actions. Functional runtime downloads are capped at ten minutes;
selected-runtime dyld cache preparation has a separate five-minute limit.
Content allows 40 minutes for its shared suites. State and Persistence allow 35 minutes.
The Battle shard and exact-build UI diagnostics allow 30 minutes, and other
package shards allow 25. Each keeps the three-minute diagnostic reserve.

CI Smoke, FullUI and explicitly selected qualified release journeys enable XCTest's
five-minute per-method execution limit. Standalone hosted reward-return checks use
that same method limit with a ten-minute command budget for Xcode startup and result
finalization, respecting a shorter inherited watchdog and the job deadline.
Exact functional diagnostics additionally cap
the command at five minutes per selected method plus three minutes for Xcode
startup/finalization, respecting a shorter inherited watchdog and the job deadline. Hosted UI preparation records memory and swap counters
after boot to distinguish resource pressure from test execution. A stuck method must
fail and retain evidence before consuming the entire batch watchdog; this does not
classify a product timeout as infrastructure. Native settings profiles, Soak and
performance runs retain their owned execution allowances.
An uncontrolled Smoke fallback uses a maximum 35-minute action budget, respecting
a shorter caller limit, instead of inheriting the full native-profile job budget.
After a failure on an ownership-verified simulator, disposable CI retains up to
four recent Trinket app IPS crash reports (2 MiB each), validating their bundle ID.
It does not run Xcode sysdiagnose: that collection has stalled result finalization
after all six Smoke methods passed. Local and foreign app reports are excluded.

The infrastructure rerun helper checks every failed concrete job and vetoes
product assertions, compiler errors and other gate failures. The derived CI OK
failure does not block that classification; rerunning failed jobs still rechecks
CI OK. The watch command attempts one such recovery, not a blanket test retry.
Before any automatic rerun or dispatch, it verifies that the remote branch still
points at the watched commit. An advanced or unreadable ref stops that mutation;
an obsolete push rerun must not cancel newer verification through concurrency.

## Gate composition

Local handoff selection and completion are owned by
[Verification](Verification.md#confidence-ladder). This section describes hosted
gates and the machinery used by explicit diagnostic/release routes.

| Gate | Composition |
|---|---|
| `ci-gate.sh` | Verifies pinned tools, checks generated outputs and idempotence, runs full-tree style and script checks, then runs the remaining [registry checks](../../Scripts/config/cheap-slices.txt). The FeatureSupport package tests cover the compiled artwork budget |
| `ci-gate.sh --fast` | Only the ordered commands in [the cheap-slice registry](../../Scripts/config/cheap-slices.txt) |
| `ci-assets-gate.sh` | Check committed prepared assets and manifest/resource integrity without source masters |
| `test-deploy.sh` | Full CI/release evidence with exact-commit hosted proof reuse and local phase checkpoints; local `ui`/`smoke` execution uses the deliberate heavy-local flag and diagnostic limits, while `--mode beta` consumes hosted proof without a local heavy run. [Release recovery](Release.md#options-and-recovery) owns checkpoint identity and invalidation |
| Main CI | Post-push on `main` (no pull-request workflow): path filter, generation/style/full script regressions, app build with smoke on the same runner, and package unit for product changes |
| Clean analysis | Explicit local `lint-analyze.sh [SwiftPath ...]` cleanup using a clean app build; unused imports fail the command; never part of CI or handoff |
| Device Release compilation | Weekly and standard manual CI run unsigned device Release compilation concurrently with independent build/smoke and package checks, with a 30-minute job budget and reserved diagnostic time; failures block that run’s `CI OK`, ordinary pushes skip it. Signing/export/upload remain TestFlight responsibilities. |
| Weekly exhaustive | Scheduled or manually dispatched exhaustive UI with all registered classes on one runner; advisory, never blocks `CI OK` |
| Performance diagnostics | Manual `performance.yml` dispatch with a validated group/repetition selection; never part of routine local or push verification |

Nightlies validate the newest installed Xcode even when the commit is unchanged:
runner images and Apple component catalogs can change independently of source.
Required pushes use an explicitly qualified toolchain; admission, preference and Metal readiness follow the
[toolchain ladder](../../Scripts/Reference.md#toolchain-ladder). Latest-toolchain
manual runs cannot reuse qualified-toolchain checks; exhaustive UI remains advisory.

`Smoke.xctestplan` and `FullUI.xctestplan` are disjoint. [Release](Release.md#local-testflight-deployment)
owns beta/full-release policy and known-failure handling;
[TestFlight evidence](#testflight-evidence-and-reuse) owns execution and reuse.
Before pushing a release candidate, `test-deploy.sh --compile-only` can expose
test-target compiler failures without executing the portfolio. Targeted UI filters
require a non-skipped execution for every requested class or method; an absent or
entirely skipped filter fails.

### Generation and package selection

Generation in full gates is intentionally uncached: CI and hosted handoff
invoke `generate.sh` directly, including repeated generation for
idempotence. Lightweight local handoff and pre-push do not regenerate. Only the
`prepare_generated_inputs` freshness path inside build/test wrappers skips
generation, and only when content, project, and asset inputs are all unchanged.

The build job compiles app test products once, runs smoke on that runner, and
publishes products for exhaustive UI. Exhaustive UI runs every registered FullUI
class on one runner with one product transfer and bounded localization sampling.
It validates the retained build artifact and may rebuild missing or incompatible
products from the current checkout. Incremental build caches are separate from product transfers.
The hosted app build prints Xcode's timing summary so compiler tasks can be compared
with the separately timed cache restore, cache save, and product archive steps.
Gate and player coverage checkouts use shallow sparse transfers. The pinned
changelog tool can validate the gate without downloading the omitted raw asset
blobs. A stalled HTTPS fetch returns control to checkout's retry logic.
Product archives use fast gzip compression; the test transfer retains its existing
product and build-stamp validation before reuse.
App-only Swift edits require generation, build and Smoke without rebuilding package test targets.
Pushes select owning packages for edits confined to their `Tests/` directories.
When only the portable Core test files change, the Linux gate runs those suites
instead of requesting a Logic Mac. [The portable runner](../../Scripts/ci-portable-core.py)
copies the unmodified manifest, sources, resources and tests into a temporary package,
then checks Swift Testing events against independent discovery. Core value, effect and talent models run
on Linux. Apple localization and main-thread tests stay in the full Core suite.
An isolated push touching only allowlisted Python regression files also skips
the Mac gate. Run `gh workflow run ci.yml -f scope=portable` for a Linux-only
diagnostic. It cannot supply standard release proof. Core production changes keep Apple
execution and also run portable checks for early feedback.
Source and shared test-support edits also select transitive dependents. Shared build
inputs, package-manifest changes, unknown ownership, and missing dependency evidence
select the full portfolio. Narrow selection requires all manifests to match the
reviewed layout fingerprints in `ci-path-filter.py`; any changed manifest retains
full coverage until its target/input ownership is reviewed and its fingerprint
deliberately updated. Tests and handoff never refresh these fingerprints.
Rewound or divergent push history, unknown comparison status, and incomplete file
inventories select all gates because merge-base comparisons can omit removed changes.
Standard manual and scheduled runs retain full package coverage; partial push
verification does not substitute for it. Native qualification follows the
[executed-scope contract](#native-pure-logic-qualification). Dispatch
`scope=qualification` for the focused same-revision comparators, or
`scope=exhaustive-pilot` to bypass standard reuse and exercise the complete
portfolio plus independent exhaustive UI. Normal exhaustive dispatches retain standard reuse.

Functional UI, packages and release journeys select installed compatible iOS 26+
runtimes through `ci-ui-profile.py`. Selection prefers booted devices, the requested
OS major, SDK compatibility and reusable instances. It records the actual model,
OS and build, prepares the dyld cache, and never downloads a runtime in CI.
Missing prerequisites produce receipts under `.DerivedData/CICoverage`.
Only the demonstrated [StoreKit denial-service defect](Release.md#testflight-troubleshooting)
defers that individual case on unqualified builds. Remaining purchase methods and
ordinary purchase Smoke stay selected; shipping ownership behavior is unchanged.

Required purchase smoke covers a real Options purchase and unlocked access. The
complete campaign-gate, purchase, recruited Warlock and battle journey remains in
`FullGamePurchaseUITests`, alongside every existing recovery case. Exhaustive UI runs
every registered FullUI class in its own advisory job, using compatible compiled
products even if smoke failed. Localization sampling and unavailable cases remain
explicit gaps. Smoke fails its required job directly. Exhaustive
aggregation reads the actual job conclusions; a masked step success cannot prove
execution. Each invocation retains its original result and diagnostics. Exact-build diagnostics
use managed agent isolation with explicit restored product and result paths, matching
Smoke and FullUI without moving the transferred products into a new build root.

### Runner admission and package isolation

[Hosted workflows](../../.github/workflows/tests.yml) own admission limits and job
membership. Ordinary verification shares one Mac for the selected Engine and
Core suites, with separate results. Content, DesignSystem and FeatureSupport
share one job. The simulator matrix admits three jobs at a
time independently of the Logic job. Both feed `CI OK`. Explicit qualification
retains separate iOS comparators. The Linux half of the required gate checks
localization and runs portable Python suites. Local gates still run both halves.

When Xcode 27 capacity is unavailable, `gh workflow run intel-logic.yml --ref main`
runs the three native suites on one standard Intel Mac. Add `-f package=BattleEngine`
to request one suite. This manual diagnostic installs the signed Swift 6.4.3 toolchain
in the disposable runner's home directory. It cannot supply CI or release proof.

[Allocation recovery](../../.github/workflows/retry-unassigned.yml) uses a standard
Linux runner on failed main pushes. It rechecks the branch head and run attempt
after 90 seconds on attempt one or four minutes on attempt two. Only a cancelled
Xcode job with no runner, no steps and GitHub's allocation annotation qualifies.
Multiple jobs can retry together when the only other failure is the aggregate
report. With mixed failures it targets one unassigned job. Test failures, job
timeouts and superseded pushes never trigger a retry of the failed test.

The Xcode watchdog keeps the wall deadline active through result export. Only
a full build or test action marker starts the shorter idle cutoff. Suite summaries
and test observer messages can precede result export by minutes. Package tests
disable unused code coverage instrumentation and retain test results and timings.

Package jobs compile/test in separate cache tenants. Persistence, AppState,
the combined Content group and BattleFeature retain independent retry boundaries;
packages do not download app products. AppState separates purchase contracts from
MainActor-heavy save/career work so that work cannot consume the purchase suite's
one-minute deadline. Filtered invocations require complete result-bundle evidence;
ignored filters, skipped purchase methods, or missing cases fail.
Native compiler state stays separate from iOS comparator state. Disposable runners
skip local age-pruning scans while retaining explicit pruning, result retention,
and simulator/guest ownership safeguards.

### Hosted proof reuse

Manual runs queue behind current branch verification without allocating a waiting
runner. They reuse successful standard checks only for the exact commit and branch,
with actual successful build/smoke, gate, and all unit jobs proving the full package
portfolio in their successful test steps, plus one available product artifact from
the same commit and attempt as its successful producing build step. A partial rerun
may reuse an earlier attempt's artifact when its original producer is unambiguous.
Skipped jobs,
ambiguous or expired products, and unreadable evidence fall back to ordinary
verification. Asset verification is reused only with its own successful job evidence;
standard manual device Release compilation still runs. New pushes supersede obsolete branch runs.
See [ci-reuse.py](../../Scripts/ci-reuse.py) for the proof contract. A completed
verified exact-commit run with a green standard gate may reuse its independently
proven standard jobs and build product when the only failures are explicitly
identified localization screenshot journeys. Missing logs, other UI failures,
and missing, failed, or cancelled required jobs reject reuse. The screenshot
failure remains recorded rather than reported as passed. A newer unproven failed
run blocks reuse of an older success for the same commit. Exact shards, artifact contracts, cache inputs, and remaining advisory
job behavior belong to the checked-in workflows ([tests.yml](../../.github/workflows/tests.yml) and
related workflow files); update this guide only when the verification policy
changes.

Product-only consumers use a separate exact-commit archive contract. A successful
archive-producing build step and its same-attempt artifact can transfer products
before other checks finish, including after a UI failure. Receiving runners still
validate commit and build environment and execute every requested journey; transfer
never certifies gate, unit, smoke, parity, or release results. Device Release builds
use their own incremental cache namespace and still invoke optimized compilation.
For controlled qualified-journey timing, dispatch `release-verification.yml` with
`fresh-evidence=true` and the exact source `commit`; prior passed journey records are
neither consumed nor saved by that comparison. Compare the same runtime and executed
selectors, and separate first attempts, reruns, setup, transfers and queue time.
Prepared asset integrity runs the same source-free byte and manifest checks on
Linux; that gate does not reserve a Mac or install Xcode and Swift lint tools.

### Build products and cache identity

`build.sh` compiles only the app. Test products transfer separately from incremental
compiler caches, preserving executable permissions, runtime shaders and artwork.
Reuse requires matching Xcode/SDK, architecture policy, configuration, test fingerprint,
and source snapshot; CI additionally requires the same commit. Missing, legacy or
incompatible metadata/products rebuild and validate again. Invalidate the product
family's old stamp before compilation so failed work cannot appear reusable.
For standard iOS simulator, iOS device and macOS SDKs, identity reads the selected
Xcode bundle's SDK version and system build metadata without starting `xcrun`.
Missing, invalid or custom SDK metadata falls back to the bounded CLI lookup;
the same version/build comparisons remain required.

The [metadata owner](../../Scripts/build-metadata.py) fingerprints source edits and
deletions, authored test plans, generated project and schemes. Markdown, compiler
caches and Xcode user state are excluded. Change cache-version prefixes when layouts
change. Artwork, audio, StoreKit, content and localization edits change the exact
cache key but retain the compatible restore prefix, allowing Xcode to rebuild
their changed generated sources/resources incrementally. Timestamp restoration
compares file bytes and mode first, including the generated workspace, shared
schemes and localization-region/StoreKit resources;
changed inputs keep fresh timestamps. Assess cache value using restore, build
and save durations together.

Each compatible app, device or package cache is refreshed on the first successful
build that lacks a match from the current UTC week. Older weeks can still seed
an incremental build. A same-week prefix hit suppresses duplicate cache writes.
Every restore still runs the build and the usual product validation.

CI package caches restore/save only each shard's declared tenants under
`.DerivedData/host/<package>` or `.DerivedData/packages/<package>`, plus compiler
input timestamps; dependencies build inside that owner. Native-only lanes omit
simulator products. The `package-v2`/`package-native-v2` namespaces exclude older
broad archives, while retaining toolchain/platform identities and prefix reuse.
Package selection namespaces keys so qualification subsets cannot replace a full
shard's immutable cache. Only manually dispatched workflows scan cache tenants and
upload their optional restored/final footprint reports. These reports follow
[output retention](../../Scripts/Reference.md#output-retention). Allocated bytes do
not measure transfer compression, cache effectiveness or game RAM; the reporter
never deletes hosted caches.

Combined gates omit a repeated API-ban slice only after style has passed; standalone
cheap slices retain the full registry. Unit mode delegates to the package runner
and its timing/diagnostic records.

Cheap slices include read-only [localization freshness](Localization.md). Relevant
handoff, locked integration and pre-push checks block on pending work without AI
calls. Existing CI builds verify extraction and compiled languages; FullUI captures
localized screenshots/hierarchies. Use actual compiled and rendered evidence for
layout, fonts and packaging.

## Player profile execution

The hosted player profile matrix admits one job at a time, using a
fresh runner for each profile and continuing after independent failures. This
contains CoreSimulator boot/shutdown failures that previously poisoned all three
profiles on one host. Each profile reserves diagnostic time and wraps preparation
and execution with `ci-run-budget.py`, so a failed prerequisite cannot be reported
as a passing build-only diagnostic. Native settings remain serial within a device.


[Player coverage](PlayerCoverage.md#ci-and-profiles) owns devices, scenarios, cadence
and acceptance. These mechanics preserve that scope when provisioning or diagnosing
`player-coverage.sh` and its native-settings helpers.

### Runtime and product preparation

Each profile job prepares the selected runtime's dyld cache before
boot. Hosted profiles use installed compatible runtimes; missing versions become coverage gaps.
Explicit local provisioning retains its architecture-aware download path.
Hosted package tests use installed-runtime selection before creating or
booting their device. During recovery, a stalled guest process stop cannot consume
the host shutdown deadline. Erase and delete still require confirmed shutdown.
Recheck runtime/device compatibility after preparation. Unavailable CI scope is
reported separately while independent portfolios continue.

Reuse only compatible exact-commit products. Missing/incompatible products rebuild,
using warm caches when available. One architecture's products can serve multiple
profiles. Executions remain serial under their owned simulator lease and retain the
build's results directory/stamps; logs and verdicts identify that directory.

### Native settings and failure evidence

Reward return and rotation proceed from boot readiness directly to XCTest,
which owns the app launch session. Native profiles check the text-size service before
any tests. They read the original value once, verify each setting change with one
readback and restore the original value after the profiles. A timed-out read gets
one retry. A failed readiness probe keeps its own phase and skips post-test
inventory.
Reduce Motion uses native Settings and restores after each class. Both methods verify
the actual SwiftUI environment; a launch argument alone is insufficient.

Settings navigation starts from the root/sidebar, uses named destination controls,
and reacquires controls after navigation/mutation. The helpers handle offscreen rows,
search dismissal and the retained Motion screen. Preparation failures attach native
Settings screenshots/hierarchy and a `[coverage prerequisite]` marker; dependent
product assertions must not proceed as if preparation succeeded.

Run each of seven native audit types separately, excluding only the opt-in diagnostic
label. Collect all findings before restoring stop-on-failure; every product violation
still fails. A native-audit timeout gets one immediate retry; a repeated timeout fails.
Each attempt retains profile, screen, audit type, runtime, issue/error attachments and
foreground captures. Scroll reward actions into view before auditing and restore
reachability afterward because the audit may move the viewport.

For a confirmed prerequisite timeout, `ci-infra-rerun.sh --run-id <id>
--player-job <job-id> --rerun` retries one selected first-attempt job on a fresh
runner. A test assertion or an unconfirmed failure requires triage.

Publish each profile's log/status before starting the next. Keep failed profiles,
soak, careers and recovery verdicts individually visible while independent checks
continue. Screenshot export failure retains the original bundle. A failed
player artifact upload gets one retry using the same evidence files. [Evidence limits](PlayerCoverage.md#evidence-and-remaining-gates)
still distinguish automated execution from visual, hardware and live-service proof.

## TestFlight evidence and reuse

A green scoped push and the qualified release journeys cover routine releases.
Do not automatically request a second complete CI run. Smoke must execute on
the push or in the qualified release workflow. Manual `scope=release` still
requires every package, both gates, asset integrity and device compilation.
Product-only pushes run script syntax on macOS. Infrastructure changes,
weekly and manual runs retain Mac tooling regressions. Ubuntu keeps running
the portable checks. See the [local release path](Release.md#local-testflight-deployment)
for the smaller set of packages required during a Mac allocation delay.

Routine beta verification uses green exact-commit standard CI, actual Smoke, and qualified
high-risk journeys selected against the last available beta. FullUI remains
weekly/on-demand; `testflight.sh --full-ui` and `release.sh` retain the complete
portfolio. Use `--mode smoke` for the optional local canary. Beta selectors batch
by Smoke/FullUI plan with StoreKit configuration and exact-method execution proof;
`testflight.sh --full-ui` requires the latest executed exact-commit verified
FullUI job and its test execution step to pass, alongside ordinary beta evidence.
The optional local UI command retains per-class phases.
An explicitly identified screenshot-only FullUI failure can coexist with independently proven standard CI;
the deployment receipt retains the workflow's failure and the separate standard
proof rather than reporting the advisory portfolio as passed.

Successful journey inputs and failed-class markers are retained in a hosted cache.
Reuse compares committed app, resources, configuration, tooling, shared helpers,
selected tests, Xcode/SDK, architecture, simulator profile, and verification
settings. Every expected UI case must execute once and pass before evidence is
saved. A failure revokes prior evidence for its class and selects that class again
on the next candidate. Pending selectors share one invocation per test plan;
complete passed selectors remain checkpointed if another selector fails.
Unknown shared helpers invalidate conservatively.

Deployment consumes an exact-commit workflow assessment and proof artifact.
Adaptive schema-two receipts match the release commit, identify the actual runner
compiler, SDK, architecture and iOS 26+ profile, and account for every critical
selector as completed or explicitly unavailable. The owner's November 7 policy
permits these gaps; they do not imply physical-device or live-service acceptance.
The local signing toolchain need not equal the runner's installed compiler.
Runtime build changes still invalidate cached journey evidence.
Before checkpointing a UI batch, its completed xcresult must report that same
guest OS build; an installed runtime listing alone does not establish execution.
Hosted verification requires the standard CI `CI OK` gate for that commit. Smoke requires completed hosted classes or actual standard CI execution. Standard reuse requires completed execution markers; a green
job containing a capability gap cannot certify full coverage. Missing, failed, cancelled, unreadable, expired, or mismatched proof
blocks hosted proof. The [release allocation policy](Release.md#local-testflight-deployment)
allows independent local proof only for documented Mac capacity delays. Resume retains signed
artifacts while awaiting CI. Signing keys and App Store Connect credentials stay
on the Mac; simulator CI needs no Apple distribution credentials.

Hosted warm builds restore source timestamps only for byte/size/mode-identical inputs
in the same checkout/toolchain context; changed, new, missing and symlinked inputs
stay fresh. [Timestamp restoration](../../Scripts/build-source-times.py)
owns that optimization; refresh its manifest only after a successful build.

`verification.json` checkpoints successful package suites and UI selectors, with
phase timings and local or hosted evidence. Resume runs only missing phases for
the same clean commit, checkout, toolchain/SDK, architecture, and simulator
profile. A changed identity invalidates the checkpoints; a failed phase never
becomes a checkpoint. Missing build products are rebuilt before remaining tests.

## Scoped static routing

Local and hosted routing read package/generation inputs and generated-output roots
through `Scripts/internal/source_ownership.py`, backed by the existing authored
registries. CI shard membership must cover that package inventory exactly once.
`Scripts/internal/path_matching.py` keeps the two existing wildcard dialects explicit:
local `matches` permits a wildcard to span separators, while hosted `glob_match`
keeps a single star within its component and uses `**` for recursive paths.
Sharing ownership facts does not combine local budgets with hosted qualification
or relax incomplete-evidence fallbacks.

Local documentation checks select edited files, inbound links to changed or deleted
targets, and affected structural owners. A directory link with a heading resolves
against that directory’s `README.md`. A plain directory link only requires the
directory to exist. Checker changes select the full gate.
Unscoped/hosted checks retain full link and structural coverage. Local localization
checks validate changed Swift and affected catalogs plus their consumers; shared
localization configuration, glossary, review and tool changes retain full coverage.
These scoped passes do not establish repository-wide freshness.

Markdown routes to documentation checks even beneath script or manifest roots.
For executable script changes, handoff passes the same path scope to the script
runner. Registered leaf families run their owning and consumer regressions;
documentation checks and their direct integration tests share a focused suite;
shared infrastructure, unknown scripts and unscoped CI run the full suite. Script
syntax follows the supplied path scope; build-input alignment remains full-tree.
Local cheap slices use the registry's declared input scopes; CI retains the
complete registry. Family
ownership follows [script regression ownership](../../Scripts/README.md#script-regression-ownership):
Python and shell consumers share `Scripts/config/script-regressions.tsv`; the
selector retains explicit full-suite exceptions. Update the input's registry row
when a leaf gains a consumer. Do not narrow shared helpers from filename
similarity alone.
