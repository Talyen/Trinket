# Verification and CI

## Confidence ladder

Run `./Scripts/handoff.sh --quiet` from the task checkout. It derives the complete
task scope from `main` (commits plus dirty files) and runs lightweight static checks.
Use hosted CI for routine coverage. Task-related local checks are preauthorized.
The ordinary completion path is implementation, static handoff, review and commit,
then protected local integration. Use judgment about the actual change to select any additional local evidence.
Use `--base <ref>` for another approved base, `--paths <files...>` for an iteration,
and `--dry-run` to preview without executing anything.

| Need | Command | Evidence |
|---|---|---|
| Ordinary task verification | `handoff.sh --quiet` | Scoped static checks; compilation and test obligations reported as deferred to CI |
| Cheap static checks only | `handoff.sh --route static --paths <files...>` | Style, scripts/docs and cheap invariants; no compilation or simulator |
| Fast native pure-logic test | `./Scripts/test-package-host.sh <Package...>` | Runs `BattleEngine`, `TrinketCore`, `TrinketContent`, or `TrinketPersistence` natively on macOS without booting a simulator; hosted iOS runs still own shipping save behavior |
| One concrete local diagnostic | Exact selector under the [single focused diagnostic limits](#single-focused-local-diagnostic) | Bounded attempts without additional approval; setup counts toward each deadline |
| Local package diagnostic | `TRINKET_ALLOW_HEAVY_LOCAL=1 handoff.sh --package <Package...> --paths <files...>` | Selected package tests, executed serially |
| Local app compilation | `TRINKET_ALLOW_HEAVY_LOCAL=1 handoff.sh --app-only --paths <files...>` | App and unchanged downstream consumers compile |
| Local UI diagnostic | `TRINKET_ALLOW_HEAVY_LOCAL=1 handoff.sh --ui <Class[/method]> --paths <files...>` | The selected registered Smoke/FullUI journey |
| Inspect changed visuals | `handoff.sh --route visual --paths <files...>` in a persistent terminal | Managed build/launch/capture session, needed for visible changes; inspect the image and the affected interaction |
| Local release qualification | `TRINKET_ALLOW_HEAVY_LOCAL=1 handoff.sh --route release --paths <files...>` | Full release verification without publishing |

Wrap the outermost command for authorized compiled and visual routes as described
below; the table shows the selected project command inside that wrapper.

The default `auto` route and local `static` route never enable compiled work,
even if a shell inherited `TRINKET_ALLOW_HEAVY_LOCAL=1`. Direct package edits,
shared-fixture consumers, app/UI changes and public-API consumer checks remain
visible as hosted obligations. Required push CI runs only the Linux `portable` jobs
(localization, module boundaries, Linux-capable script regressions split across two runners, and the complete TrinketCore,
TrinketContent and BattleEngine suites, including the balance-tool targets); it does **not** compile iOS or run Smoke or
the iOS-only packages. Pushes that touch app or package code also start the advisory
[Mac push check](../../.github/workflows/mac-push.yml), which compiles the iOS app and runs the
save tests natively; it can queue for hours and never blocks `Trinket CI` or a release. Weekly and
manual (`gh workflow run ci.yml -f scope=standard`)
lanes own the iOS build, Smoke and full packages. FullUI, performance and player
coverage run only by explicit dispatch. Use judgment on whether to run a fast local check
before landing: static handoff + push is sufficient for docs, scripts, localization,
and trivial edits, whereas public API changes, Swift 6 concurrency/`Sendable` edits,
`#available` branches, and XcodeGen/resource changes benefit from a focused local
compile or native package check first.
The preview and report list selected and deferred work; a skipped or unexecuted
check never counts as passed. Default selection does not certify visual quality.

For script changes, ordinary local handoff checks syntax and cache-path alignment
with `test-scripts.sh --syntax-only`; regression suites remain visible as hosted
obligations. `--fast` still executes tests and is not a static-only gate. Use exact
focused regressions under the diagnostic limits when local evidence is needed.

Explicit selectors run only that selected work; they do not replace static landing
checks. `--route focused` is optional and `diagnostic` remains a compatibility alias.
`--isolate` is also retained for compatibility; isolation is automatic. Ordinary
verification needs no additional user approval or manual environment flags.
Local compiled work uses the resource controls below. The [release workflow](Release.md#local-testflight-deployment) manages its own admission.
Dry-run previews need no opt-in. Bounded local visual inspection is authorized under the limits below.

Wrap the outermost authorized local build, compiled test, or simulator/rendered
inspection command with the shared host admission helper, including when invoking
handoff or another wrapper. Use `--wait 900 --timeout 300` by default. For an
essential physical-device build or performance investigation, a justified limit up to 900 seconds is allowed;
investigate a timeout before extending it. Run heavy evidence before acquiring the
integration lock. The shared host policy at
`~/Developer/.coordination/README.md` owns admission and recovery.

Local heavy entrypoints (`build.sh`, compiled `test*.sh`, `run-simulator.sh --isolate`,
`install-device.sh`, `performance.sh`, `player-coverage.sh`, `playthrough-sweep.sh`, etc.)
also automatically enter `trinket_host_admit` before allocating resources when no
outer lease exists. This fallback does not replace the required outermost wrapper:
automatic admission hardcodes `--timeout 300`, so legitimately longer runs
(`performance.sh`, `player-coverage.sh soak`, Release `install-device.sh`,
`profile-device.py --build`) **must** be wrapped externally with `--timeout 900`.
Hosted CI and nested commands reuse their existing ownership; human simulator play
is unchanged. The helper defaults to `~/Developer/.coordination/heavy_lane.py`;
`CODEX_HEAVY_LANE_HELPER` can select its existing location.

### Exit-code triage

| Exit code | Meaning |
|---|---|
| `75` | Host admission busy or helper missing (no build or simulator started; retry later) |
| `2` | Policy/environment prerequisite missing (`TRINKET_ALLOW_HEAVY_LOCAL=1` required, missing Xcode, or pending TestFlight check) |
| `1` | Actual test, build, lint, or contract failure |

| Authorized local work | Admission wait | Execution deadline |
|---|---|---|
| Authorized TestFlight fallback | Up to 900 seconds | Fifteen minutes per phase or UI batch |
| Single focused diagnostic | Up to 900 seconds | Five minutes per attempt; retry a timeout under the same limits |
| Essential build or simulator inspection | Up to 900 seconds | Five minutes by default; applicable device exceptions follow the shared host policy |

Before landing, follow [review and integration](Development.md#landing-and-review).
Local integration requires static checks and review. Visible changes also need [visual inspection](#visual-inspection). Other local compiled evidence is not required. Report hosted verification as pending.

## Completion states

- **Locally verified:** the selected local checks passed; read the report for its scope.
- **Locally integrated; hosted verification pending:** reviewed work landed on local main. This completes an authorized local task when no other requested local work is missing.
- **Hosted verified:** required hosted checks passed for the intended revision.

Report missing hosted evidence separately for local-only tasks. Task reports
record local landing and pending hosted verification automatically. Follow the
[repository push policy](../../AGENTS.md#workspace-and-workflow) and the
[release procedure](Release.md#shipping) for publication.

## New iOS release readiness

Use this at a major iOS/Xcode adoption boundary, not for every UI change.
[Platform support](ApplePlatformReference.md#platform-support) owns the supported
window and beta/stable policy; [toolchain selection](../../Scripts/Reference.md#toolchain-ladder)
owns command setup. Record host macOS, Xcode build, SDK, runtime, device, app revision, and
observed outcomes so beta evidence is distinguishable from release evidence.

1. During betas, compile with the candidate SDK and run existing focused journeys
   on its runtime. Review relevant release notes, deprecations, native component
   changes, and useful new APIs.
2. Inspect Play, Collection, Homestead, Options, a detail sheet, and a battle on
   the new runtime: safe areas, floating chrome, legibility, hit targets, card
   input, dismissal, and meaningful feedback. Check icon appearances through the
   [icon workflow](ApplePlatformReference.md#app-icon). Retain PD-014's scope.
3. Check save/relaunch, an interrupted battle, and purchase/restore using existing
   fixtures and the owning integration routes. Check physical audio/haptics only
   on a device; use the [feedback reference](../../.agents/skills/apple-design/performance-and-feedback.md).
   Synthetic StoreKit/CloudKit results do not replace their release prerequisites.
4. When CI first selects a new major toolchain,
   verify runner availability, generation idempotence, app
   Release compilation, and routed package/smoke checks. Simulator coverage
   starts at [iOS/iPadOS 27](PlayerCoverage.md#ci-and-profiles). Do not download an
   older runtime. Review the iOS 18 compatibility floor and both branches of any new
   availability checks in code, use a device already on an older iOS when one is
   available, and report the rest as unverified. Confirm the leased simulator's runtime: a
   cached simulator name or the build SDK alone is not runtime coverage.
5. Complete existing release verification and report missing runtime/device or
   service prerequisites as gaps. Platform readiness does not authorize publishing.

Use existing isolated runners and tests. Do not add a permanent full-device matrix
or snapshot suite merely to record an OS transition. When a supported runtime is
unavailable, report it; do not claim the support window has been verified.

## Generated project consistency

`./Scripts/generate.sh` runs XcodeGen through the pinned wrapper with a fresh
cache location on every invocation. Command flags live in
[verification commands](../../Scripts/Reference.md#development), generation
inputs in `Scripts/build-inputs.env`, and the content/asset workflow in
[content and manifests](../AgentContext/content-and-manifests.md). When changed
paths select generation, the full handoff plan regenerates, then forces a second
generation to check idempotence. Routine local handoff defers that work.
Manual and weekly CI regenerate once and compare with committed output; only
the full `ci-gate.sh`, including during release verification, checks idempotence.
Generate the outputs needed for an authored-input change through the owning workflow.

Edit the authored inputs, never the generated project or processed outputs.
When the staged project is stale, run `./Scripts/generate.sh`, review the
project diff, and stage the canonical output with its inputs. Staged-project
validation and push safeguards follow
[Development](Development.md#local-hooks-and-push-discipline); pre-push checks committed
output completeness, while manual and weekly CI regenerate and compare the
result with committed output.

The project-output registry includes the workspace descriptor, shared schemes,
Info.plist, and entitlements alongside the project file. Staged validation checks
those outputs and generated UI-plan selections, including newly generated files
omitted from the index.
The committed-output and idempotence gates also cover the shared schemes used by
build runners that skip generation.

## Local simulator budget

### Choosing UI verification

Use automatic handoff for ordinary work. A changed interaction or accessibility
identifier also requires its relevant hosted journey evidence; handoff selects
Smoke obligations automatically. Use the [Testing rubric](Testing.md#ui-keep-drop-rubric)
when no existing journey owns the outcome. For a bounded local reproduction, use
`--ui Class[/method]`; do not run the complete hosted portfolio on the laptop.

### Visual inspection

Changes a player can see need rendered review before local integration. Changes
with no visible effect do not, nor do short wording changes in an existing layout
with no fit or readability risk. If rendering is blocked, say why and report the
appearance as unverified. Use the shipping UI and real game content
on a managed simulator or selected device. Inspect the image at normal presentation
size and exercise relevant interactions before making claims about appearance or
behavior. Compare matching states for before/after claims. Record the build, device,
screen and state, and save useful evidence in `.DerivedData/Deliverables/`.
Report the scope and any unavailable evidence accurately.

Bounded local build, launch, capture and iteration remain authorized without
separate approval. Use the [simulator skill](../../.agents/skills/ios-simulator/SKILL.md)
or [device skill](../../.agents/skills/ios-device/SKILL.md), preserve lease isolation,
and state the scope before running. Use the resource controls below for broader checks.

### Execution limits

No extra permission is needed for task-related local checks or retries, including
compiled, package, simulator, performance, script and release checks. Choose the
smallest useful scope and use shared host admission for heavy work. Publication
and physical-device changes retain their separate authorization rules.

For local diagnostics and release checks, set
`TRINKET_ALLOW_HEAVY_LOCAL=1` with the selected command. Local package checks then
execute serially; UI workers remain serialized and app builds use two workers.
Visual inspection and interactive play retain their bounded build/launch
exceptions. Bare FullUI additionally requires
`TRINKET_ALLOW_FULL_UI=1`. Never forge `CI`/`GITHUB_ACTIONS` or use flags to bypass
resource policy. Stubbed script fixtures may simulate these environments without
starting real builds or simulators. Focused regressions use one worker and the
five-minute default deadline; set `TRINKET_SCRIPT_TEST_JOBS=1` for script
regressions. Other authorized local script runs use at most two workers.

### Single focused local diagnostic

For a focused diagnostic, identify the concrete question first. Select one exact
test method or one small, directly relevant test suite/file; an entire package,
unfiltered UI plan, performance sweep or release suite does not qualify.

Wrap the outermost command with the shared host admission helper using
`--wait 900 --timeout 300`. Admission wait and execution time are separate: the
five-minute execution budget includes generation, compilation, simulator setup and
the test itself. Use one worker and the existing
isolated checkout and managed simulator lease. Set `TRINKET_ALLOW_HEAVY_LOCAL=1`
only on that command. For example:

```sh
python3 "${CODEX_HEAVY_LANE_HELPER:-$HOME/Developer/.coordination/heavy_lane.py}" \
  --owner "$CODEX_THREAD_ID" --wait 900 --timeout 300 -- \
  env TRINKET_ALLOW_HEAVY_LOCAL=1 TRINKET_ISOLATE=1 \
  TRINKET_PACKAGE_TEST_JOBS=1 TRINKET_SERIAL_TESTS=1 \
  ./Scripts/test-package.sh --only-suite LabyrinthVictoryCompletionTests TrinketAppState
```

For a suite outside the package's main test target, use the `target/suite` form,
for example `--only-suite BattleBalanceToolsTests/BalanceFindingsReporterTests`.
The selected target is included even when balance-tool tests are otherwise skipped.

A busy lane or deadline ends the attempt. Retry a timed-out diagnostic under the
same limits; investigate before widening the selector or changing the deadline.
Preserve logs and report what actually ran. For broader work, use the relevant managed suite and its own limits. Continue
independent source work while waiting for admission. A focused run supplies
diagnostic evidence only; it does not replace final static handoff or hosted
qualification.

### Repeating a check

Run a check once when a change behaves the same every time. Repeat only for a
problem that appears at random, and set the count from how often it appears.
Stop at the first result that settles the question. Run the on-screen tests
before the repeats, so a separate failure shows up early.

For an app that sometimes opens to a blank screen, keep the older build and compare:

```sh
python3 Scripts/launch-check.py <new .app> --against <old .app> --broken-save
```

The check uses its own temporary simulator and deletes it afterwards. It rejects
two copies of the same build, measures the old build's rate, then runs the new one
only as often as that rate requires. Wrap it with the shared host admission helper.

### Local play

`trinket-run` and `run-simulator.sh` still build and launch for interactive play.
Manage only leased simulators or an explicitly selected physical device, and never
terminate another chat's Xcode/Simulator processes. Simulator isolation and recovery
are owned by [SimulatorOperations](SimulatorOperations.md).

For hosted qualification, execution deadlines, gate composition, and cache contracts,
see [VerificationInternals](VerificationInternals.md).

## Style and boundary ownership

| Check | Owns |
|---|---|
| SwiftFormat | Mechanical Swift formatting, modifier ordering, and preferred rewrites |
| SwiftLint | API idioms, semantics, size, and unsafe operations |
| `check-ui-style.py` | Product colors, materials, and chrome routed through `TrinketDesign` |
| `check-api-bans.sh` | Repository-banned legacy observation/navigation/tab/single-parameter `onChange` APIs, `.tabBarMinimizeBehavior`, and XCTest-outside-UITests migration |
| `check-exclusivity-footguns.sh` | Suspicious `inout` access to stored properties |
| `check-agent-invariants.sh` | BattleEngine entropy, test `Task.sleep`, persistence `try?`, undocumented concurrency escapes, launch artwork pin release in `TrinketApp`, authored alerts/confirmation dialogs outside Reset Game Progress and the lost iCloud save question, `@Environment(PlayerSaveStore.self)` naming (`playerSave`), `PlayBrowsingStack` `BattleSession` isolation, SwiftLint disables without reasons, package folders without `Package.swift` or `Sources` |
| `check-accessibility-ids.py` | Unique `AccessibilityID` constants; UITests must query `AccessibilityID.*` |
| `check-module-boundaries.sh` | Package layering, UI-framework isolation for non-UI packages, and imports |

The shell policy commands delegate to `check-swift-policy.py`. Their rule owners
share fail-closed search, source context, and reporting in
`Scripts/internal/policy_scan.py`; the UI style and cache-path checks reuse the
same search/report boundary.

API bans and SwiftLint suppression reasons are enforced by the scripts in the
table above (pinned SwiftFormat token export through
`Scripts/internal/swift_policy.py`); SwiftLint has no custom-rule mirrors.
Comments and string literals are not API usage; code inside string
interpolation is. A suppression requires a nonblank ` - <reason>` in its
actual line comment, including when that directive follows code. Flag and
syntax details live in each script's usage text.

`Color.primary`, `.secondary`, and `.clear` remain valid adaptive primitives.
Feature-specific product colors and visual effects go through the design system.
Use a checker-approved `UIStyleCheck: allow - reason` annotation only for a
narrow content/art exception that the semantic API cannot express; never use it
to bypass product chrome routing.

## Failures and reporting

Handoff writes a compact report under `.DerivedData/Deliverables/Verification/`
with commit/dirty state, scoped input hashes, commands, outcomes and deferred work.
Integration records the main base, full task scope and local completion state,
and preserves deliverables outside the checkout. Explicit compiled reports retain
whole-source and toolchain fingerprints as provenance; integration does not demand
or trigger local compilation. No manual verification transcript is required.
Previews establish no execution evidence. A capture alone does not establish visual review.

`--quiet` prints phase outcomes and bounded failures. Follow the printed full-log
or documentation-report paths to inspect all relevant failures.
[Output retention](../../Scripts/Reference.md#output-retention) owns log lifetimes
and protection of historical evidence.
Missing Xcode makes selected compilation incomplete, with exit code 2; static-only
checks can pass without Xcode and prove only their static scope.

Classify failures using the assertion and a bounded reproduction: task regression,
pre-existing defect, unrelated work, or environment/tooling failure. Fix confirmed
in-scope defects; never weaken checks, omit task paths, or overwrite unrelated work
to obtain a pass. When a run reports multiple failures, fix all confirmed causes
together before rerunning rather than cycling one error at a time. Report the command,
known cause and remaining verification when blocked. Rerun affected checks after a
fix; broaden only when new evidence warrants it.

Test additions/retirement follow [Testing](Testing.md#consolidation-and-retirement).
Read structured invocation reports before raw build logs; use
[CI diagnostics](../AgentContext/ci-diagnostics.md) for hosted failures. Commit/push
safeguards follow [Development](Development.md#local-hooks-and-push-discipline); hosted CI
runs after the push.
