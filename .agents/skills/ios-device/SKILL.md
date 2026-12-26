---
name: ios-device
description: Build, install, inspect, operate, debug, or profile Trinket on a physical iOS device, including native Xcode device-interaction sessions and Instruments measurements over USB or Wi-Fi. Use for real iPhone or iPad work; simulator work uses ios-simulator.
---

# Physical device deployment, inspection, and profiling

See [Verification](../../../Docs/Platform/Verification.md#confidence-ladder) for
local authorization and host admission. Wrap the outer build/install or
profiling command once with `heavy_lane.py` (nested builds reuse that
admission), replacing `<thread-id>` with this chat's identifier.

For layout-only checks, use [ios-simulator](../ios-simulator/SKILL.md) instead;
reserve physical devices for real timing/hitches, Metal/artwork memory behavior,
physical audio/haptics, or StoreKit/CloudKit device checks. Simulator sessions
own their own native controller, so don't open a second one from chat tools.

## Build and install

Select the physical device explicitly under [Session ownership](#session-ownership),
then run:

```bash
python3 "${CODEX_HEAVY_LANE_HELPER:-$HOME/Developer/.coordination/heavy_lane.py}" \
  --owner '<thread-id>' --wait 900 --timeout 300 -- \
  ./Scripts/install-device.sh --device '<name|id>'
```

The script builds with code signing, installs via `xcrun devicectl`, and
launches the app. Pass `--release` for an optimized Release build (use
`--timeout 900` on `heavy_lane.py` for Release builds), `--no-launch` to install
without launching, and `--verbose` for full `xcodebuild` output.

Prerequisites: a physical iPhone or iPad connected via USB or local network,
paired with this Mac, with Developer Mode enabled. `DEVELOPMENT_TEAM` in
`project.yml` and Xcode-managed profiles handle signing automatically. If the
app is already installed, you can inspect device evidence first and only rebuild
when needed.

## Native device interaction

Use Xcode's native device tools when an inspection needs screenshots, the
accessibility hierarchy, or device input. The
[input reference](references/apple-device-interaction.md) covers hierarchy
format and event syntax.

### Session ownership

- **Target explicitly**: select the device by name or identifier, never a
  default destination. An externally owned simulator session follows the same
  rule with its exact UDID under
  [Simulator operations](../../../Docs/Platform/SimulatorOperations.md#inspection-lease-and-capture).
- **Choose the right session tool**: inspect current tool metadata, then use
  `DeviceInteractionStartSession` for an already-installed app or
  `DeviceInteractionStartWorkspaceSession` when a workspace build/install is
  needed.
- **Per-run overrides**: for workspace launches, prefer `commandLineArguments`
  and `environmentVariables` over scheme edits (omit them to keep scheme
  defaults, or include `$(inherited)` when appending).
- **Clean up**: end the session with `DeviceInteractionEndSession` before
  finishing, including on errors, because the native runtime is expensive to
  leave open.

### Capture and input

Current Xcode exposes `DeviceInteractionSynthesize` (taking
`interactSessionKey`); check its tool metadata for supported events and
coordinate constraints.

Capture before acting so you have the current screenshot and hierarchy
`hitPoint` coordinates, then observe again after input to confirm the result.
When reporting findings, include the device/build identity, what you exercised,
and any limits (for example, screenshots verify layout rather than animation
feel, haptics, or hardware performance). If native tools aren't available, note
the missing prerequisite.

The input reference is an adapted Apple Xcode export; its snapshot and refresh
procedure live in [Apple skill references](../../../Docs/Platform/ApplePlatformReference.md#ios-device-snapshot).

## CPU and hitch profiling

For physical-device CPU and hitch measurements, prefer the repository's
validated wrapper—manual attachment and device-wide recording have known
failures on this setup:

```bash
python3 "${CODEX_HEAVY_LANE_HELPER:-$HOME/Developer/.coordination/heavy_lane.py}" \
  --owner '<thread-id>' --wait 900 --timeout 900 -- \
  python3 Scripts/profile-device.py --device '<physical UDID>' --build --duration 30
```

Use `--timeout 900` when passing `--build` (Release compile + symbol prep +
capture + symbolication can exceed 300s). On iterative profiling passes where
the Release app hasn't changed, omit `--build` (or pass `--app`) to reuse the
installed build much faster.

See the [physical-device profiling workflow](../../../Docs/Platform/PerformanceInvestigationPlaybook.md#physical-device-profiling-over-wi-fi)
for installed-app reuse, existing Release builds, symbol preparation, trace
validation, and connection troubleshooting.
