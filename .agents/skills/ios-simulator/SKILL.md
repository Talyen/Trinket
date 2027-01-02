---
name: ios-simulator
description: Launch, inspect, capture, or debug Trinket on iOS Simulator using a managed lease and Computer Use or native Xcode tools. Use before simulator operations or UI verification.
---

# Simulator inspection

Visible changes need [visual inspection](../../../Docs/Platform/Verification.md#visual-inspection).
Skip launching the simulator for changes with no visible effect. `handoff.sh --route visual` wraps this same managed launcher.

For interactive inspection, start the managed launcher in a persistent terminal
and keep its session alive:

```bash
python3 "${CODEX_HEAVY_LANE_HELPER:-$HOME/Developer/.coordination/heavy_lane.py}" \
  --owner '<thread-id>' --wait 900 --timeout 300 -- \
  ./Scripts/run-simulator.sh --isolate --inspect
```

Replace `<thread-id>` with this chat's identifier. The outer `heavy_lane.py`
wrapper's `--timeout 300` covers the full build, setup, and interactive window
combined—plan your inspection steps upfront and send `stop\n` promptly rather
than idling. See
[Verification](../../../Docs/Platform/Verification.md#confidence-ladder) for
authorization and admission limits.

Once `Inspection ready` prints, send commands to that same terminal's stdin:

- `status\n`: device/build target and available inspection routes.
- `capture\n`: screenshot plus product metadata saved in Deliverables.
- `relaunch\n`: restart the installed app with its last arguments in this same session.
  Prefer navigation for additional screenshots, then `relaunch -launch-screen battle\n`
  or `relaunch -seed-test-progress -reset-state -disable-cloud-sync -selectedTab homestead\n`
  for a different launch state. Arguments replace the previous list, including
  `-development-unlocked`. Repeat any required save isolation flags. Relaunch
  neither rebuilds nor reinstalls. Rebuild after source changes.
- `native\n`: discover Xcode tools, start one native session for the leased
  UDID, and capture its screenshot and hierarchy (the controller retains the
  session key).
- `event <command>\n`: send an Xcode interaction command on that session and
  capture the result (see the
  [input reference](../ios-device/references/apple-device-interaction.md) for syntax).
- `stop\n`: close the native session and release the lease cleanly.

## Safeguards and interaction tips

- **Lease isolation**: target only the exact leased UDID in `simctl` commands
  (never `booted`), and let the managed scripts handle shutdown and recovery
  ([Simulator operations](../../../Docs/Platform/SimulatorOperations.md#inspection-lease-and-capture)).
- **Prefer `capture` over `native` when screenshots suffice**: `capture` uses
  plain `simctl screenshot` with no Xcode bridge; reserve `native` for when you
  actually need the accessibility hierarchy or coordinate input (`event`), since
  it allocates a bridge and per-device reservation.
- **One native session**: when using `native`/`event`, don't open a
  second native session alongside the controller's. See
  [native session recovery](../../../Docs/Platform/SimulatorOperations.md#native-session-recovery)
  if a start looks stuck.
- **Diagnose before retrying**: if `capture`, `native`, or a launch fails or
  times out, inspect `status` and logs and stop cleanly rather than spawning a
  second launcher or retrying blindly.
- **Computer Use / Device Hub**: if native tools aren't available, use Computer
  Use against the printed device UI path, confirming the leased simulator is
  selected in Device Hub's sidebar (Xcode 27) or Simulator (older Xcode).
- **Repeatable checks and failures**: use existing XCTest journeys for
  repeatable flows ([Verification.md](../../../Docs/Platform/Verification.md#choosing-ui-verification))
  and [CI diagnostics](../../../Docs/AgentContext/ci-diagnostics.md) for
  build/test failures. Keep in mind that the simulator doesn't reflect real
  device performance or physical haptics.

## Launch options

Add `--unlocked` for fully unlocked gameplay (reseeds a separate dev save and
disables cloud sync; see
[Purchases](../../../Docs/Platform/Purchases.md#local-development)). App
arguments follow `--` (see [TrinketUITests/README.md](../../../TrinketUITests/README.md)
for supported `-launch-screen` and test-seed flags):

```bash
./Scripts/run-simulator.sh --isolate --inspect --unlocked -- -launch-screen hero:wildcard
```

Simulators run iOS 27 or later; do not download or pin an older runtime.
To pin an exact installed runtime, set both selectors before launch (exact
versions fail fast if missing rather than falling back; `TRINKET_SIM_OS_MAJOR`
picks the newest installed runtime in that major):

```bash
TRINKET_SIM_DEVICE_TYPE=com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro \
TRINKET_SIM_OS_VERSION=27.0 ./Scripts/run-simulator.sh --isolate --inspect
```

## Evidence capture

The inspection terminal's `capture` command saves screenshots directly to
Deliverables. For video recording or a custom path, set `SIMULATOR_UDID` to the
leased UDID printed by the active session:

```bash
mkdir -p .DerivedData/Deliverables/Inspection
xcrun simctl io "$SIMULATOR_UDID" screenshot .DerivedData/Deliverables/Inspection/trinket-screen.png --type=png --mask=ignored
xcrun simctl io "$SIMULATOR_UDID" recordVideo .DerivedData/Deliverables/Inspection/trinket-motion.mp4
```

Stop `recordVideo` with SIGINT. If you're diagnosing missing accessibility
content, Accessibility Inspector can be pointed at the leased simulator
(selecting all processes helps preserve the connection across app relaunches).
