# Command reference

Follow [AGENTS.md](../AGENTS.md#workspace-and-workflow) for the everyday workflow.
The examples below select a task; use a command's `--help` where supported for its
complete syntax. Script parsing and configuration remain authoritative. Low-level
wrappers are for diagnostics/tooling, subject to [execution limits](../Docs/Platform/Verification.md#execution-limits).

### Development

| Example | Purpose |
|---|---|
| `./Scripts/generate.sh` | Generate authored derived content and the Xcode project; `--assets` includes media, `--skip-xcodegen` selects content/asset codegen only |
| `./Scripts/build.sh` | Compile the app; `--release-device` selects unsigned iOS Release compilation |
| `python3 Scripts/agent-brief.py --status --read --paths <files...>` | Read scoped safeguards and ownership; `--full --read` expands linked contracts, `--task <concern>` selects indexed concern depth |
| `python3 Scripts/content-inspect.py --id <id>` | Inspect content; `--name`, `--trigger`, and `--references` support rule/caller investigation |
| `node Scripts/agent-worktree.mjs create --task <slug>` | Create an isolated task checkout from committed local main |
| `node Scripts/agent-worktree.mjs integrate` | Land under the shared lock and clean the finished checkout; `--keep-worktree` retains it for ongoing work. [Review and recovery](../Docs/Platform/Development.md#isolated-chat-workflow) own preconditions |
| `node Scripts/agent-worktree.mjs cleanup` | Remove a previously retained integrated checkout or retry incomplete cleanup. [Evidence and cleanup](../Docs/Platform/Development.md#evidence-and-cleanup) explains what is preserved |
| `node Scripts/agent-worktree.mjs evidence [path...]` | Preserve task-local evidence without expiry, or print its durable directory |
| `node Scripts/agent-worktree.mjs list` | List registered checkouts |
| `node Scripts/agent-worktree.mjs remove --task <slug>` | Remove another integrated checkout from primary; refuses dirty/unmerged tasks. With ignored files present it follows the `cleanup` safeguards |
| `./Scripts/new-plan.sh <PlanName>` | Scaffold an execution plan under [Plans](../Docs/Plans/README.md) |
| `./Scripts/ensure-ci-tools.sh` | Install pinned tools |
| `./Scripts/update-tools.sh --apply` | Update tool pins and installation; omit `--apply` for a report |
| `./Scripts/run-simulator.sh --isolate --inspect` | Hold a managed build/launch/inspection session; [simulator operations](../Docs/Platform/SimulatorOperations.md#inspection-lease-and-capture) own targeting and recovery |
| `./Scripts/promote.sh` | Build once in isolation and install on Trinket Run; no launch by default |
| `./Scripts/install-device.sh --device <name-or-id>` | Build/install/launch on selected physical hardware through host admission and the shared Xcode runner; `--release` selects optimized testing; device names/IDs must resolve to exactly one paired physical device before building; omitting `--device` requires exactly one paired physical device |

Handoff defaults to the complete task against `main`: commits plus dirty files,
deletions and both rename endpoints. Briefing requires an explicit scope; use
`python3 Scripts/agent-brief.py --base main` for that same complete task.
`--base <ref>` selects another comparison base, `--paths` selects an iteration, and `--working-tree` selects dirty
files only. Briefing `--paths` requires individual repository-relative files, not
directories; use `rg --files` to identify files before selecting the intended scope.
Worktree creation accepts `--base` only for a user-specified alternative.
For a concrete local diagnostic, add `--diagnostic-package <package>`,
and `--diagnostic-suite <suite>` to a scoped briefing. For a visual inspection,
add `--visual-command`. Briefing uses `CODEX_THREAD_ID` for the host owner; pass
`--owner <thread-id>` to override it or when it is unavailable. It uses the same
`CODEX_HEAVY_LANE_HELPER` override as the local admission fallback. These print the
bounded outer command without running it or granting broader authorization.
Never omit task paths from final verification. Integration's `--reviewed-main <commit>`
records combined-main review; `--keep-plan` retains intentionally unfinished plans.

For simulator play, humans omit `--isolate`; `trinket-run` is the alias installed by
`setup-git-safety.mjs`. Agents use the managed pool. `--agent N` requires an existing
parent lease. `--unlocked` uses the separate [Debug gameplay fixture](../Docs/Platform/Purchases.md#local-development);
arguments after `--` reach the app. Native input/capture follows the
[simulator skill](../.agents/skills/ios-simulator/SKILL.md).

### Optional retrieval

Use `rg`, file reads and Git diffs. The briefing is the sole required retrieval
command. `agent-diff.py --summary` condenses generated-output diffs. `agent-search.py`
(including `--callers`) and `agent-read.py` document themselves through `--help`.
Caller hints are lexical, not resolved Swift call graphs; concern indexes are
navigation, not coverage proof.

### Localization

| Example | Purpose |
|---|---|
| `python3 Scripts/localization.py run` | Translate and independently review pending entries; resumes matching work |
| `python3 Scripts/localization.py job` | Prepare manual work for another AI tool and print its finish command |
| `python3 Scripts/localization.py check --paths <files...>` | Read-only scoped gate |

[Localization](../Docs/Platform/Localization.md#agent-workflow) owns review,
fingerprints, interruption and compatibility aliases. Only explicit local `run`
invokes AI; hooks, builds and CI validate without AI calls.

### Verification

[Verification's confidence ladder](../Docs/Platform/Verification.md#confidence-ladder)
owns handoff selection, examples, local/hosted scope and visual review. Start with
`./Scripts/handoff.sh --quiet`; `--dry-run` previews without execution.
For final plan checks, `--final` requires closure unless `--keep-plan` explicitly
retains unfinished work. Integration supplies that final static gate.

| Diagnostic/tooling entry point | Purpose |
|---|---|
| `./Scripts/assert-generated-output.sh` | Compare generated paths with HEAD; `--idempotent` regenerates and checks stability, `--regenerate` regenerates before HEAD comparison. Follow [generation policy](../Docs/Platform/Verification.md#generated-project-consistency) |
| `./Scripts/build-for-testing.sh --app-only` | Compile app/UI test products; omit `--app-only` to include package schemes. `--reuse` requires valid source/toolchain/product metadata |
| `./Scripts/test-package.sh <Package...>` | iOS package tests; help covers suite filters, destinations and bounded repetition |
| `./Scripts/test-package-host.sh --compare-ios <Package...>` | Native executed-scope proof and iOS comparison under [qualification](../Docs/Platform/VerificationInternals.md#native-pure-logic-qualification) |
| `./Scripts/test-ci-packages.sh <Package...>` | Hosted dispatcher for qualified native or iOS package scopes |
| `gh workflow run diagnostic-ui.yml -f source-run=RUN_ID -f tests='Class/testMethod'` | Exact-build diagnosis; `mode=smoke`, `ui`, or `soak`. The source run must use `scope=exhaustive` or `scope=release`, whose products expire after one day. Missing/incompatible proven products fail without rebuilding |
| `./Scripts/test.sh style` | Format, lint, UI style, API bans, exclusivity, invariants and accessibility IDs |
| `./Scripts/test.sh unit` / `smoke` / `ui <Target>` / `performance` | Low-level test routes; full UI needs its separate opt-in and execution scope |
| `./Scripts/ci-gate.sh` | Full local gate; hosted CI runs its Linux half and checks generated output in the build job. `--fast` selects only [cheap slices](config/cheap-slices.txt) |
| `./Scripts/test-scripts.sh --paths <files...>` | Scoped script syntax/regressions; docs run unless already checked by the caller |
| `python3 Scripts/check-docs.py` | Full links/structure gate; `--paths` scopes edited/inbound documents, `--final` checks plan closure. `check-plans.py` retains global metadata validation |
| `./Scripts/check-api-bans.sh` | Legacy API and XCTest-outside-UITests policy |

### Headless playthroughs

[Headless playthroughs](../Docs/Platform/HeadlessPlaythroughs.md) owns scenario,
replay, isolation and interpretation. Careers compile a test product and use a
Simulator; bounded local diagnostics follow [execution limits](../Docs/Platform/Verification.md#execution-limits).
Help acquires no lease and needs no opt-in:

```sh
./Scripts/playthrough-sweep.sh --help
TRINKET_ALLOW_HEAVY_LOCAL=1 ./Scripts/playthrough-sweep.sh --scenarios 4 --seed 42 --horizon 2
TRINKET_ALLOW_HEAVY_LOCAL=1 ./Scripts/playthrough-sweep.sh --replay-bundle PlaythroughReports/example/career-0000
TRINKET_ALLOW_HEAVY_LOCAL=1 ./Scripts/playthrough-sweep.sh --crash-proof
```

Help lists mode, party, policy, access, scenario, baseline and worker options.
`--output` requires a new directory. Read `report-agent.md` first, then complete
analysis in `report-agent.json`; `report.html` is for human review and `report.json`
plus worker evidence for targeted diagnostics. Manual coverage careers follow
[Player coverage](../Docs/Platform/PlayerCoverage.md#ci-and-profiles).

### Assets

| Example | Purpose |
|---|---|
| `./Scripts/generate.sh --assets` | Prepare media; `--kind` selects art, music, sfx, app-icon or all |
| `./Scripts/report-art-memory.sh --enforce` | Check estimated full-catalog decoded size; omit enforcement for a report. [Interpretation](../ArtManifest/README.md#decoded-memory-report) |
| `./Scripts/ci-assets-gate.sh` | Committed asset integrity without source masters |
| `python3 Scripts/asset-library.py --relink --kind art` | Preview unique exact-content repairs within repo `AssetSources/`; `--apply` writes them. Prepare media afterward to refresh receipts |
| `./Scripts/prepare-audio-assets.sh music` | Focused audio preparation; also accepts `sfx` or `all` |

### Release

[Release](../Docs/Platform/Release.md) owns prerequisites, authorization, recovery
and complete examples. These entries do not authorize publishing.

| Example | Purpose |
|---|---|
| `./Scripts/setup-testflight.sh` | Install locked local deployment tools; [configuration](../Docs/Platform/Release.md#one-time-testflight-setup) stays outside Git |
| `./Scripts/testflight.sh --doctor` | Read-only prerequisites; `--dry-run` previews. Standard beta upload runs local verification (or hosted proof via `TRINKET_DEPLOY_HOSTED=1`) |
| `./Scripts/test-deploy.sh --compile-only` | Compile every test target without release certification; help lists beta/smoke/ui modes and checkpoint options |
| `./Scripts/release.sh --dry-run` | Preview release artifacts; isolated preparation uses `--no-tag`, then tags the verified integrated commit under [the release procedure](../Docs/Platform/Release.md#produce-release-artifacts) |

Requested local deploy suites use the heavy-local flag. Standard TestFlight
defaults to local qualified verification (with Linux push CI green); set
`TRINKET_DEPLOY_HOSTED=1` for hosted proof. `--full-ui` always requires the
exact-commit hosted FullUI result and never falls back to local tests. Doctor and
dry-run need no opt-in. Archive/export still use the shared host lane under the
release procedure.

### Diagnostics

| Example | Purpose |
|---|---|
| `python3 Scripts/test-timing.py report` | Suite timing/hotspots; `show --last 10` lists runs, `record` imports a result and `assert-budget --mode <mode> --max-wall <seconds>` checks recorded wall time |
| `./Scripts/performance.sh --list` | List the manual performance matrix; scenario/group selection and measurements follow the [playbook](../Docs/Platform/PerformanceInvestigationPlaybook.md) |
| `./Scripts/record-time-profiler.sh --output <path.trace> --time-limit 8s` | Host process Time Profiler; all-process capture is opt-in, never `xctrace --device` |
| `python3 Scripts/profile-device.py --device <UDID> --duration 30` | Physical CPU/hitch capture with retained matching symbols; [profiling](../Docs/Platform/PerformanceInvestigationPlaybook.md#physical-device-profiling-over-wi-fi) owns build/install and interpretation |
| `python3 Scripts/build-symbols.py --link --archive PATH --ipa PATH --receipt PATH` | Validate symbol UUIDs/payload and preserve a complete release backup |
| `./Scripts/testflight.sh --verify-symbols BUILD` | Read-only Apple symbol-status check; success requires confirmation |
| `./Scripts/agent-watch-ci.sh --sha <commit>` | Follow hosted checks and report failures for the given revision |
| `./Scripts/ci-diagnostics.sh <RESULTS_DIR>` | Aggregate diagnostics; `--cleanup --keep` deliberately retains output. [Retention](#output-retention) owns expiry |
| `./Scripts/change-budget.sh --paths <files...>` | Advisory surface signals; counts are not justification quotas |
| `./Scripts/prune-derived-data-cache.sh` | Prune safe old build artifacts |
| `python3 Scripts/report-profile-inventory.py --output /new/inventory.json` | Metadata-only legacy profiling XML inventory; no hashing, compression or deletion |
| `python3 Scripts/report-cache-footprint.py report --packages BattleEngine --native-only true --output /new/cache.json` | Report selected/unrelated package tenant allocation without reading build contents |
| `python3 Scripts/simulator-idle-cleanup.py --check` | Preview human-session idle cleanup; [operations](../Docs/Platform/SimulatorOperations.md#optional-human-session-idle-cleanup) owns opt-in installation/removal |
| `./Scripts/balance-sweep.sh` | Headless battle balance sweep |

### Resource reports

`python3 Scripts/report-build-size.py --archive /path/Trinket.xcarchive --output /new/evidence`
records universal app/catalog sizes, encoding groups and receipt source identity.
`--app /path/Trinket.app` inspects an existing build instead. An expressly requested
local diagnostic may add `--export-thinned` using existing signing credentials,
the heavy-local flag and shared host lane. It never uploads or requests provisioning
updates. Exported IPA catalogs are inspected inside temporary scope; native size
reports, compact encoding groups, logical sizes and logs survive. Failed exports
retain universal inventory/diagnostics without claiming thinning succeeded. These
are local Xcode estimates, neither certified App Store delivery sizes nor RAM.

`report-profile-inventory.py` defaults to the external artifact store's `profiles`
root; `--root` selects another capture root. Choose a new output outside that root.
It separates raw trace XML, unknown XML and named export candidates and always
reports zero bytes eligible for deletion. Metadata, adjacent traces and keep/owner
controls do not prove reproducibility or inactivity: verify capture identity,
regeneration and consumers before a migration, preserving needed evidence first.

### Internal helpers

Find an internal helper through its calling command, hook or workflow. These are
maintenance pointers, not additional workflow steps. Helpers without dedicated help:

| Helper | Owner / interface |
|---|---|
| `package-diagnostics.py [--verbose] <worker-output-dir> <packages...>` | Package runner's deduplicated diagnostics |
| `restore-ci-test-products.sh [--downloaded] -- <rebuild-command> [arguments...]` | Receiving runner's product validation/rebuild |
| `stage-ci-test-artifact.sh` | Runtime products, stamps and environment metadata archive |
| `report-exhaustive-ci.py <jobs.json>` | Advisory conclusions from paginated job results |
| `ci-diagnostics.sh --stage-artifacts <RESULTS_DIR> <ARTIFACT_DIR>` | Structured evidence outside source results and ancestors |
| `check-staged-project.sh`, `agent-push-gate.sh`, `validate-commit-msg.sh` | Git hooks; push gate is automatic, never a manual post-commit step |
| `run-env.sh`, `xcode-runner.sh`, `build-freshness.sh`, `ensure-simulator.sh` | Build/test isolation, execution, freshness and stamps |
| `lint-analyze.sh [SwiftPath ...]` | Explicit heavy local clean app analysis through host admission; unused imports and zero analyzed files fail; outside handoff/style |

All helper paths are under `Scripts/`. `verify.py --dry-run --paths …` exposes
handoff's structured plan; `build-metadata.py --help` describes build identity.
Gate composition and checker owners live in [Verification](../Docs/Platform/Verification.md#style-and-boundary-ownership)
and [VerificationInternals](../Docs/Platform/VerificationInternals.md#gate-composition).
Media helpers are invoked by `generate.sh --assets`; content codegen by `generate.sh`.

| Configuration | Owner |
|---|---|
| Tool pins | `tool-versions.env` |
| Build/package/generation roots and test plans | `build-inputs.env`; `format-dirs.env` sources it for formatting roots |
| Generated output ownership | `config/generated-paths.tsv` |
| Diagnostic budgets / simulator queries | `config/diagnostic-limits.env` / `simctl_json.py` |
| Cheap gates / regression selection | `config/cheap-slices.txt` / [script regression registry](README.md#script-regression-ownership) |

`lib/` owns shared mechanics; domain policy stays with its command. Unknown
regression inputs fall back to the full suite through `script_test_selection.py`.

## Toolchain ladder

Ordinary CI prefers the known Xcode entries in [ci-xcode.json](config/ci-xcode.json).
If none is installed, it uses the newest installed release build, or the newest
installed beta when that is the only choice. An image rollout does not require a
pin update before CI can run. Actual image, compiler identity and selection reason
appear in logs and summaries. `toolchain=latest` selects the newest installed
compiler independently. Weekly CI and hosted release journeys always use it, and player
coverage does by default. `scope=release` fails when no qualified Xcode is installed. Local scripts honor `DEVELOPER_DIR`, otherwise using the
Mac's selected Xcode. Cache/product reuse still verifies the actual compiler.

Manual `toolchain=latest` runs can set `xcode-build` to an exact candidate product
build (for example `27A9275`). Every job must find that build installed or fail;
the explicit diagnostic selector never substitutes another build.
Leave the field blank for normal newest-installed validation.

Admit or prefer a newer build in `ci-xcode.json` only after exact-candidate `toolchain=latest` CI proves
that exact build's Metal readiness, app/smoke and package tests, and a local
`./Scripts/build.sh --release-device` with that Xcode proves device Release
compilation, which those runs do not cover. Commit the qualified list, then run
`gh workflow run ci.yml -f scope=standard`, because pushes never use Xcode; a marketing version alone cannot
distinguish two betas. Confirm that every relevant job reports the same product
build; mixed-build results cannot qualify a candidate. Ordinary CI may
use different installed builds across runners during a rollout; caches and product
transfers still require their actual selected compiler identity.
[setup-ci-xcode.py](setup-ci-xcode.py) reads the product
version plist, logs the exact build, and exports job-local `DEVELOPER_DIR` without
changing global `xcode-select`.
Changes to the setup script or qualified list need a manual standard run; pushes do not exercise them.

Jobs that need Metal first compile and link a small shader for the simulator SDK.
If that fails, setup attempts Apple's component download up to three times with
bounded waits under the same runner user and selected Xcode as the build, then
repeats the shader check. Download success or an installed
status alone cannot establish readiness. An unavailable catalog fails setup with
its logs intact; it does not count as game/build verification. This avoids
mistaking a runner image rollout or missing beta catalog for a game regression.

[Platform support](../Docs/Platform/ApplePlatformReference.md#platform-support)
owns the supported OS window and how beta validation is used.

`testflight.sh` resolves that local selection once and uses it for verification,
archiving, and export, without changing global `xcode-select`. Its upload receipt
records the exact Xcode version. Use an Apple-supported distribution toolchain;
successful local compilation alone does not establish upload eligibility.

Check [Apple's supported macOS range](https://developer.apple.com/xcode/system-requirements)
as well as the Xcode version. An older Xcode command-line build can succeed even
when its GUI cannot open on a newer macOS. macOS updates do not replace a separately
installed `Xcode-beta.app`; update Xcode itself and then verify command-line selection.

For release artifacts, use the matching stable installation explicitly without
changing global `xcode-select`. These examples assume the conventional app names;
check the reported version/build and substitute the actual installed path:

```sh
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcodebuild -version
DEVELOPER_DIR=/Applications/Xcode-beta.app/Contents/Developer xcodebuild -version
```

Version queries and local automatic/static handoff do not compile Swift or
validate a runtime. Use the handoff report to identify deferred obligations.
Task-related local checks need no separate permission. Heavy selectors require
`TRINKET_ALLOW_HEAVY_LOCAL=1` under [Verification](../Docs/Platform/Verification.md#execution-limits).
Beta compile/runtime results remain prerelease evidence, not release qualification.
Confirm the simulator runtime separately; an existing managed device can use a different OS
than the SDK. `--no-build` rejects missing metadata or incompatible build environments; CI also
checks the producing commit and rebuilds incompatible transferred products. Leave `SDKROOT`
unset unless the owning workflow requires it so SDK and compiler stay aligned.

If the simulator toolchain is unavailable, run lightweight path-scoped handoff
and report the CI-owned build/test evidence as pending. Generation and the full
CI gate are not toolchain-free fallbacks: content generation can compile the
ability-inventory tool, and the full gate requires the heavy-verification route.
Do not claim full verification until the routed compiled checks have passed with
the required toolchain.

### Output retention

`python3 Scripts/report-storage.py` reports free space, guarded cleanup summaries,
protected reasons and the next release review without mutation. Add `--details` for
individual decisions and checkout state, or `--evidence-details` for task-level sizes.
Clean status and ancestry do not prove inactivity;
APFS allocation estimates may share extents and are not reclaimable-space promises.
`python3 Scripts/report-evidence.py` emits a read-only JSON inventory of retained
evidence, artifact classes, byte-compared duplicate groups, protection markers and
read errors. The comparison is a point-in-time audit; open-file ownership, native
metadata and shared APFS extents are not determined by matching bytes.

This matrix owns artifact lifetimes and cleanup eligibility. The executable owners
are [output retention](internal/output_retention.py),
[release-copy validation](../Docs/Platform/Release.md#options-and-recovery),
[evidence preservation](../Docs/Platform/Development.md#evidence-and-cleanup) and the
producing hosted workflows. Age alone never proves that an artifact is disposable.

| Artifact | Default lifetime / review point | Removal conditions |
|---|---|---|
| Successful test/gate invocation bundles, reports and raw logs | Until consumers finish | Producer cleanup removes successful output after staging; explicit keeps remain protected |
| Producer-sealed XCTest results, diagnostic logs and build-comparison artifacts | At least 24 hours; normally three days; 2 GiB soft budget | Existing producer/task lifecycle removes oldest unchanged sealed records first; newest bundle per kind, owners, locks and explicit keeps survive. Legacy/unsealed and unknown evidence stays review-only |
| Local timing entries and temporary guidance receipts | 24 hours per timing entry; one day of inactivity for checkout-scoped guidance receipts | Existing expiry removes eligible entries/receipts individually |
| Idle task compiler scratch under `.DerivedData/runs/` and legacy `Packages/*/.build/` | One day without writes (`TRINKET_RUN_MAX_AGE_DAYS`) | Cleanup checks ownership, leases, keeps and open files under the simulator allocation lock; preserves tenant products and evidence |
| Compiler scratch and agent products retired at task creation | Same idle-cache window | Known agent app/package/host intermediates and product directories; preserves package checkouts, diagnostics and shared compilation caches; no-build requests reject missing products |
| Shared primary/device compiler scratch and build products | Same idle-cache window | Managed producers register a lifecycle lease; cleanup also rejects open files and active or uninspectable Apple build/debug processes. Device products can be rebuilt and do not require a retained profile copy |
| Local release-check compiler output under `.DerivedData/local-release/` | Three days without writes | Same guards as shared build products; results, logs, package checkouts and compilation caches stay. The next local release check rebuilds |
| Successful IPA inspection / thinned-export scratch | Until inspection consumers finish | Scoped temporary cleanup retains compact validation/size proof; failed inspection output and explicit keeps remain available |
| Ready or exported TestFlight duplicate working copies | 24 hours after verified preservation and last receipt write | Deployment-locked hash/UUID/receipt validation; exported runs remain resumable from the verified backup; unbacked, unknown, mismatched, active or kept copies remain protected |
| Completed or explicitly abandoned release archive, IPA and symbols | Until superseded by a newer ready build for the same app, or explicitly abandoned with `discard_artifacts`; superseded exported or uploaded attempts also need a receipt idle for three days | Retire under the deployment lock; preserve current, newer and recently active releases, receipts, manifests and reservation records |
| Task deliverables and preserved evidence snapshots | Recognized visual captures: 24 hours; routine static reports: seven days; sealed diagnostics: three days / 2 GiB. Whole automatic snapshots of removed checkouts: 14 days (`TRINKET_EVIDENCE_MAX_AGE_DAYS`), or 24 idle hours once a newer snapshot of the final commit exists | Preserve active branches, open files and keep markers, including the marker `agent-worktree.mjs evidence <paths>` adds. Source, unclassified and non-evidence deliverables last until their whole snapshot expires; expiry is journaled where applicable |
| Recognized profile traces, copied device binaries/symbols and XML | 24 hours after capture and last payload write | Retain result metadata, active or unknown leases and explicit keep markers; unclassified investigations remain caller-owned |
| Hosted logs, bounded diagnostics, compact timing, size reports and native qualification evidence | 14 days | Workflow expiry, subject to GitHub's repository retention cap |
| Exact qualified release proof | 30 days | [Release verification workflow](../.github/workflows/release-verification.yml) owns this exception |
| Hosted reusable build products and full performance results | One day | Consumer window only; missing/expired products follow existing rebuild/validation policy |

All local removal preserves live or unknown owners, leases, locks, keep markers
and unavailable process/open-file inventories. Symlinks are never followed.
Shared Xcode/host/device caches, pinned tools, generated freshness state and
arbitrary legacy build directories are outside ordinary expiry. Managed simulator,
UI and build leases record their checkout and explicit output paths, with PID/start
identity. Cleanup can disregard a valid disjoint lease only while serializing its
final mutation with the same lifecycle lock used by producers. Legacy, malformed,
uninspectable, missing-path, user-replaceable symlink and retargeted-path leases
remain globally protective; deployment
locks remain independent. Process queries inspect this invocation/direct owner,
exact recorded lease PIDs and scoped open files. Cleanup is
explicit or opportunistic through existing tools, with no background job.

Start with `python3 Scripts/cleanup-outputs.py --dry-run`. It lists candidates,
protection reasons and allocated bytes. Use the same flags with `--apply` to
perform the cleanup. Choose at most one of the following scopes.

| Scope | What it covers | Options |
|---|---|---|
| Default | Disposable output and idle caches in this checkout, including `Packages/*/.build`, so the next balance sweep may rebuild | `--primary` selects the primary checkout. `--experiments` adds the named CPU optimization, BalanceSweep refactor and Labyrinth host-test builds. `--resources` adds release duplicate checks, which can hash large archives. |
| `--intermediates-only` | Idle compiler scratch in this checkout | `--products` includes known agent app, package, host, `HostedProducts` and `LocalizationCI` caches. Use `--primary` for the primary checkout or `--worktrees` to scan registered, unlocked task checkouts. |
| `--release-duplicates-only` | Verify up to one backed-up ready or exported release in this checkout | `--all-release-duplicates` verifies all candidates. `--primary` selects the primary checkout. |
| `--retired-releases-only` | Superseded completed releases of the same app and explicitly abandoned deployments marked `discard_artifacts` in the primary checkout | Retires known archives, IPA exports and compiler scratch from older attempts in the run. Receipts and compact artifact manifests survive. |
| `--expired-evidence-only` | Recognized local visual captures, inactive snapshot captures, standard `device-*` profile payloads and recognized `.trace` bundles in shared storage | `--evidence-limit N` sets the maximum items per pass (default 32). Custom profile locations remain caller-owned. |

For a decision receipt, add `--receipt PATH` to single-checkout compiler cleanup
or release-duplicate verification. For example, task creation runs compiler
cleanup with `--primary --intermediates-only --products` and writes its receipt
under `.DerivedData/Retention/`. It first retries up to 20 seconds of removals for
landed checkouts still recorded as `cleanup-pending`, then expires idle caches in
registered task checkouts, including `.claude/worktrees`. Preview the retries with
`python3 Scripts/agent-integrate.py --retry-pending-cleanup --dry-run`. It also attempts up to 64 evidence expirations
within 20 seconds. Adjacent snapshot files share bounded open-file checks and
one expiry journal flush. Worktree cache cleanup rechecks each registration
before inspecting its caches.

Before acquiring its deployment lock, local TestFlight deployment runs both
release passes against the primary checkout, including all verified duplicates.
A busy or ambiguous owner defers cleanup. Retired or abandoned builds can no
longer be resumed or locally diagnosed. See [Release](../Docs/Platform/Release.md#options-and-recovery)
for release validation and recovery.

Managed TestResults producers seal only recognized artifacts written during that invocation.
Routine task preservation seals generated `.xcresult` trees, plain logs and known
simulator build-comparison archives; no legacy snapshot is retroactively opted in.
The existing task-creation maintenance runs at most 64 expirations per pass, keeping
compact manifests/provenance and the newest raw result per kind. A minimum 24-hour
window remains even over budget. Active worktrees, lifecycle locks, open files,
changed members, saves, original assets, source, footage and signed releases stay
protected. Rejected or unavailable process inspection defers removal.
`python3 Scripts/agent-integrate.py --diagnostic-retention-dry-run` lists this exact
sealed policy without mutation; it does not apply the broader explicit cleanup scope.

Task creation also runs a bounded, incremental pass over inactive task snapshots.
On macOS it losslessly compresses eligible old text and clones exact duplicate
files at matching paths within a branch when filesystem support and byte/metadata
checks permit. Candidates are 1–128 MiB files last modified at least seven days ago;
each pass attempts at most four. Verification reports stay outside this path;
native result, archive, symbol and trace contents may only use exact clones, never
compression or conversion.
Paths remain unchanged; active, open, kept, recently modified, ACL-bearing and
unknown evidence is skipped. Per-file allocated-byte estimates can overstate real
free-space gains on APFS. Unclassified evidence is not compacted.

```sh
python3 Scripts/cleanup-outputs.py --keep BalanceSweepReports/investigation
python3 Scripts/cleanup-outputs.py --release BalanceSweepReports/investigation
```

Keep/release accepts existing paths in known repository output roots.
`ci-diagnostics.sh --cleanup --keep` uses the same persistent marker.
`TRINKET_KEEP_REPORTS=1` keeps wrapper output until released;
`TRINKET_CLEANUP_TEST_ARTIFACTS=0` defers cleanup through downstream consumers.
Custom destinations outside these roots remain caller-owned.

Check GitHub's repository cap before relying on a workflow's requested window:
`gh api repos/Talyen/Trinket/actions/permissions/artifact-and-log-retention`.
A lower repository cap shortens retention; changing it affects future evidence
and cannot restore expired objects.
