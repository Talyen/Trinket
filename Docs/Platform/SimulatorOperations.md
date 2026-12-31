# Simulator and local Xcode operations

## Isolation rules

- Agents use `--isolate` and the managed `Trinket Agent N` pool (Simulator.app
  name **Trinket Agent 1**, **Trinket Agent 2**, …). Never run ad-hoc
  `simctl shutdown all` or erase shared devices.
- Humans omit isolation. The `trinket-run` alias (`alias trinket-run='cd <repo> && ./Scripts/run-simulator.sh'` — installed by `node Scripts/setup-git-safety.mjs`) and local tests use **Trinket Run**.
- Close SwiftUI Previews before long verification runs. Set
  `TRINKET_CLEANUP_PREVIEW_SIMS=0` only while intentionally keeping previews.
- Erase is a recovery operation after a failed cold boot, not routine cleanup.
  If simulator recovery fails, the Xcode runner stops without retrying the old
  destination and preserves the failed attempt’s log and result bundle.
  When recovery succeeds, the retry also retains the original log, result bundle
  (when present), and failure manifest under `raw/retry-attempt-*` in the results
  directory. Existing forensic upload policy applies; successful CI runs normally
  upload structured reports only.
  Shutdown bounds both commands and polling; missing or unreadable device state
  fails recovery before erase or deletion. Preview reclamation uses simctl after
  confirmed shutdown rather than deleting Xcode’s backing directories directly.
  Quiet and verbose Xcode runs use the same wall-clock and post-result idle
  watchdogs; verbose output does not disable timeout protection.

`Scripts/run-env.sh` leases a simulator and a corresponding
`.DerivedData/runs/agent-N/` tree. Linked Git worktrees share simulator leases,
UI concurrency reservations, and simulator cleanup locks in the primary checkout's
`.DerivedData`; build products and generation locks stay in each checkout.
Live or ambiguous checkout-local reservations and lifetime watchers from older
script versions block new claims until their owning runs finish.
Agent simulator launches automatically record
their lease owner and device identity, including launches from nested commands.
A detached watcher waits for lease release or owner exit (OS notifications on
macOS), then immediately starts cleanup on local machines. CI keeps a 60-second grace period.
It reserves the slot before shutting down the exact still-unleased agent device;
new leases, renamed human devices and foreign XCTest guests are preserved. Busy
lifecycle locks retry; a replacement registration supersedes the old watcher.
Failed or timed-out cleanup observations retry after five seconds, preserving the
ownership record and rechecking leases before another shutdown attempt.
`TRINKET_AGENT_SIM_IDLE_SECONDS` can select a 0–3600-second grace period.
No extra registration or cleanup commands are required. **Trinket Run** stays
available for human play unless the optional host idle cleanup below is enabled.
Existing top-level hygiene also reclaims unleased excess
boots. Every active lease is protected, even when multiple agents are running. In CI (`GITHUB_ACTIONS=true`) there is no human `Run`, so the
legacy single-warm rule across all managed devices still applies. Preview
devices are reclaimed and bulky artifacts age-pruned. Nested commands release
only their own leases. Cancellation stops owned child processes before EXIT
cleanup releases locks and leases (process safety: [AGENTS.md](../../AGENTS.md#workspace-and-workflow)). A lease
left by a crashed run is reaped when its pid is dead. Age alone never revokes
a live owner’s lease; an ambiguous lease remains reserved for inspection.
Process-probe permission errors preserve the owner; only confirmed process absence
authorizes stale-lock recovery.

Stale lock recovery is serialized by an adjacent `.reclaim` directory in
[`Scripts/lib/lock.sh`](../../Scripts/lib/lock.sh). Missing or malformed cleanup
lock owners also remain reserved. Interrupted recovery leaves its claim in place;
inspect the claim's `pid` and confirm recovery has stopped before removing it manually.

### Single simulator on a shared Mac

Enable with `git config --local trinket.singleSimulator true` in a trusted clone.
Linked worktrees share this setting. Disable with
`git config --local --unset trinket.singleSimulator`. CI ignores it.

Local agents wait up to 120 seconds for a busy slot, then retry on a later run.
Before boot, they wait up to 120 seconds for another simulator in the default
device set to close. They can request a graceful shutdown of idle Trinket Run and
standard iPhone/iPad simulators, one at a time. Idle means ten minutes without the
device UI or Xcode in front, a test, debugger or device command, or a new boot,
with at least ten minutes of guest uptime. Typing in other apps does not count as
use, and a build elsewhere only delays the shutdown. No conflicting lease may exist.
This reads the once-a-minute record of the idle cleanup below. Without a live record,
ten minutes of Mac input inactivity is required instead. Ambiguous ownership, transitions
and custom device names block the new boot. A timeout names the device in the way and
says whether it is in use or when a retry can close it; it never triggers erase or
recovery. The human launcher also respects active agent slots.

This coordinates Trinket commands. A separate project or an Xcode window can
still boot another device independently. The setting runs no background service.

### Optional human-session idle cleanup

`python3 Scripts/simulator-idle-cleanup.py --install` enables a per-user macOS
LaunchAgent. It checks once per minute and, after ten minutes of observed
inactivity, gracefully shuts down **Trinket Run**. Device Hub, Simulator, or
Xcode in the foreground always preserves the session and restarts the interval,
including controller play or reading without keyboard input. Tests, debuggers and
device commands restart it too. Input in other apps does not, and a failed check
keeps the previous interval.
`--idle-seconds` selects a different timeout when installing.

Live or ambiguous leases, inspection/lifetime records, builds, XCTest guests,
device commands, and Xcode Preview agents prevent cleanup. Cleanup reserves the
human run slot and agent allocation lock, then refreshes ownership and activity
before shutdown. Only the uniquely named **Trinket Run** is a shutdown candidate;
agent devices, foreign devices, and saves are never erased. After shutdown, the
tool requests a normal quit of the previously observed Device Hub/Simulator
process only when every default-set simulator is shut down, no simulator guest
processes remain (including custom device sets), and activity is still idle.
It never force quits a device UI or closes Xcode.

The job uses the primary checkout, survives login, and saves one bounded status
record at `~/.local/state/trinket-simulator-idle/status.json`. `--status` reads it;
`--check` reports current eligibility without shutting anything down, and
`--uninstall` disables the job without changing devices. Missing activity or
ownership evidence preserves the session and records the reason. This opt-in
host policy is separate from the short agent lease-release grace period.

## Inspection lease and capture

Explicit runtime/profile inventory and settings commands each have a 30-second
deadline, including queries made before the boot watchdog starts.

Follow the [simulator skill](../../.agents/skills/ios-simulator/SKILL.md) for
launch, runtime selection, terminal commands, input and capture. The launcher
leases a device through `Inspection ready` until `stop`, EOF or cancellation;
confirm exit before considering that lease released. Never run another simulator
job against the inspection slot. A booted device or printed UDID does not prove
a live lease. Explicit `--agent N` is valid only under an existing parent lease;
otherwise let `--isolate` acquire a slot. Launch-only runs release their lease on exit.

Reuse the same inspection for multiple captures of a build. Navigate in the app
or enter `relaunch` to restart with the last arguments. For a different launch
state, `relaunch -launch-screen battle` replaces the prior arguments, including
development save flags. The controller targets the same bundle and leased device
without rebuilding or installing again. Source changes require a new build.

The controller owns one native Xcode session for its leased simulator and its own
bridge process. It never closes foreign workspaces or sessions. Physical devices
and externally owned native sessions use the
[ios-device skill](../../.agents/skills/ios-device/SKILL.md#native-device-interaction) directly.
A full pool means another run owns the capacity; host memory pressure may also
require deferring another inspection or build.

### Native session recovery

Native discovery is lazy; unavailable tools leave capture and Computer Use usable.
A discovered capability does not prove an interaction succeeded. Uncertain starts
or failed closure retain
`.DerivedData/Deliverables/Inspection/native-session.json` and a shared per-device
reservation under the primary checkout's `.DerivedData/InspectionSessions/`.
Confirmed closure removes them. Bridge shutdown waits for EOF, then escalates
through termination and kill only for the controller's own unresponsive bridge;
this does not confirm native-session closure or remove uncertain-session guards.
Inspect the recovery record and Xcode before
retrying; never delete the guard or start a replacement session beside an
uncertain/controller-owned session.

### Evidence preservation

The skill owns capture commands; [Verification](Verification.md#visual-inspection)
owns review and evidence guidance. If a tool cannot express a gesture's timing,
use existing focused coverage or report that limitation without claiming its feel
was verified. Neither native tools nor Computer Use guarantee Duo display routing.

Inspection metadata records the checkout revision observed at launch, not compiled
source freshness. Retain build provenance and the screen/state actually reviewed.
Save captures under `.DerivedData/Deliverables/`; integration preserves them outside
the checkout and retains the checkout until explicit cleanup.
[Development](Development.md#evidence-and-cleanup) owns preservation, immediate evidence
copies and cleanup. Preservation alone does not establish visual or interaction review.

### Duo display routing

When a Duo capture is black or input has no effect after folding, compare the
rendered display, app process and actual window dimensions before diagnosing the
game. Native interaction may report `NotRun` for a running app, capture the inactive
display, or change orientation metadata without resizing the app. Use Device Hub's
pose and Rotate controls to change geometry. These tool limitations do not weaken
the rotation journey.

Under the live lease, `xcrun simctl io "$SIMULATOR_UDID" enumerate` identifies the
display IDs accepted by screenshot/recording `--display`. Resolve them for the
current device. Capture the active display explicitly when the default targets the other
screen. A readable capture establishes layout, not successful touch routing.

Follow the simulator skill's bounded observation/rebind recovery after Device Hub
changes windows. Accessibility control activation can remain usable while
coordinate gestures fail with `noWindowsAvailable`; report the unexercised gesture
instead of treating a control activation as equivalent touch evidence. If a
recorder reports resource busy, preserve foreign recordings and use one owned
recording with before/after captures rather than starting simultaneous displays.

## Optional mirror (isolated → human)

Handoff is headless by default. An expressly requested local mirror uses
`TRINKET_ALLOW_HEAVY_LOCAL=1` with `handoff.sh --isolate --mirror`; the option is
guarded because it builds and installs on **Trinket Run** when the changed paths
require an app or package build. Routine lightweight handoff cannot mirror an app.
The mirror is install-only by default; it does not launch
the game. Mirroring holds an isolated build lease and the Trinket Run lease,
builds the app once, and installs that exact product. Build or install failure
fails the requested mirror. Other agent simulators and their builds are never
selected as mirror targets or fallback products. Use the launcher when foreground
inspection is needed.

[Development commands](../../Scripts/Reference.md#development) and `Scripts/promote.sh` own mirror
commands and environment switches. A passing handoff without `--mirror` does not
mean the human simulator has the new build installed.

## Launch visibility

Simulator app builds use ad-hoc code signing through `Scripts/lib/app-build.sh`.
Keep that explicit override: the generic Xcode runner disables signing for isolated
package tests, but CloudKit-enabled app launches require the Simulator's embedded
iCloud entitlements.
`ENTITLEMENTS_ALLOWED` alone does not preserve them in an unsigned app product.

`./Scripts/run-simulator.sh` (the `trinket-run` alias) builds, installs, opens the selected
Xcode's device UI, and launches the app on the leased device. Opening Device Hub
or Simulator does not guarantee that the target screen is visible; confirm the
device selection through the [ios-simulator skill](../../.agents/skills/ios-simulator/SKILL.md). Legacy
Simulator's `-CurrentDeviceUDID` argument only affects a fresh launch. The launcher
reports UI-open failures separately from app-launch failures, so a successful
headless launch is not visual verification. An opted-in handoff mirror does not
launch by default. Agents use `./Scripts/run-simulator.sh --isolate --inspect`
to keep their lease throughout inspection.
The launcher locates the app from the successful build's target output when it
identifies exactly one existing product. Missing or ambiguous output falls back
to Xcode's build-settings query before installing anything.

## Xcode IDE loop

Scripted local Debug Simulator builds compile only the host architecture,
including app launches and package/test builds. This avoids compiling Intel
Simulator code on Apple silicon (and vice versa). CI (`CI=true` or
`GITHUB_ACTIONS=true`), Release configurations, and device builds retain the
SDK's standard architecture coverage. The shared build arguments own this
selection; app signing, test selection, and per-slot caches are unchanged.

Normal app compilation and simulator play omit code-coverage instrumentation;
test builds keep their test-plan coverage settings. Generated content, assets,
and project freshness are shared across simulator tenants in
`.DerivedData/GeneratedInputs/`. A preparation lock prevents two launches from
regenerating the same checkout independently; build products and simulator leases
remain separate. A verified existing tenant stamp seeds shared freshness on the
first launch, avoiding an extra generation pass.

To share build products with scripts, set Workspace Settings → Build Location to
Custom, Relative to Workspace:

- Products: `.DerivedData/Build/Products`
- Intermediates: `.DerivedData/Build/Intermediates.noindex`

Routine verification uses automatic handoff for lightweight static checks;
compilation and tests stay hosted. Expressly requested local diagnostic selectors
follow [execution limits](Verification.md#execution-limits).
Avoid asset generation during Swift-only work,
and avoid opening both the app project and a nested package in separate Xcode
windows. `prune-derived-data-cache.sh` safely removes old local artifacts while
keeping useful warm products.

## CrashReporter setup

Simulator guest services can show misleading crash sheets after intentional
device teardown. On a development Mac, install the Additional Tools matching
your Xcode major version from
[Apple Developer Downloads](https://developer.apple.com/download/all/?q=Additional%20Tools),
open CrashReporterPrefs, and select **Basic**. Log out or reboot afterward.

Do not unload ReportCrash system-wide. Investigate a sheet when it appears
without recent simulator teardown or accompanies a real boot/test failure.

## Watchdogs and diagnostics

The routed runner terminates only its own hung host `xcodebuild` tree; it does
not shut down simulators as a timeout response. Use the structured results and
[CI diagnostics](../AgentContext/ci-diagnostics.md) before inspecting raw logs.
Before simulator tests start, the runner records existing XCTest guests on its
leased device. Lease-owner cleanup stops surviving guests created during that run,
including suspended launches owned by `launchd_sim` rather than `xcodebuild`.
Pre-existing guests and other devices remain protected. A hard-killed owner leaves
its baseline for recovery before the next test starts on that device. A reused slot
only recovers guests when the recorded device matches its current device; failed
process snapshots prevent tests from starting without a trustworthy baseline.
Relevant timeout and pool environment-variable defaults live in `Scripts/run-env.sh`
and `Scripts/lib/xcode-watchdog.sh`.
