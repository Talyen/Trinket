#!/usr/bin/env bash
set -euo pipefail
TRINKET_ENTRY_ARGS=("$@")

cd "$(dirname "$0")/.."
# shellcheck source=lib/tools.sh
source Scripts/lib/tools.sh
trinket_prepend_pinned_tools

AGENT_SLOT_ARG=""
INSPECT=0
UNLOCKED=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --unlocked)
      UNLOCKED=1
      shift
      ;;
    --inspect)
      INSPECT=1
      shift
      ;;
    --isolate)
      TRINKET_ISOLATE=1
      export TRINKET_ISOLATE
      shift
      ;;
    --agent)
      if [[ $# -lt 2 ]]; then echo "--agent requires a slot number" >&2; exit 1; fi
      AGENT_SLOT_ARG="$2"
      TRINKET_AGENT_SLOT="$2"
      TRINKET_ISOLATE=1
      export TRINKET_AGENT_SLOT TRINKET_ISOLATE
      shift 2
      ;;
    --help|-h)
      cat <<'USAGE'
Usage: ./Scripts/run-simulator.sh [--isolate] [--agent N] [--inspect] [--unlocked] [-- app arguments]

Builds Trinket and launches it. By default targets Trinket Run (human).
Use --isolate to acquire an available agent lease or reuse an inherited lease.
Use --agent N only under an existing parent lease for Trinket Agent N; it does not acquire one.
Use --inspect in a terminal to hold the lease; type capture to save evidence or stop to release it.
Use --unlocked for Debug-only Full Game access and a freshly seeded, separate development save.
Arguments after -- are passed to the app (for example -- -launch-screen hero:wildcard).
USAGE
      exit 0
      ;;
    --) shift; break ;;
    -*) echo "Unknown argument: $1" >&2; exit 1 ;;
    *) break ;;
  esac
done

LAUNCH_ARGS=(-appearance dark)
if [[ "$UNLOCKED" == "1" ]]; then
  LAUNCH_ARGS+=(-development-unlocked)
fi
LAUNCH_ARGS+=("$@")

if [[ "$INSPECT" == "1" && ! -t 0 ]]; then
  echo "error: --inspect requires an interactive terminal session." >&2
  exit 1
fi

# Human play keeps its existing lifecycle; managed agent inspection shares host admission.
if [[ "${TRINKET_ISOLATE:-}" == 1 ]]; then
  source Scripts/lib/verification-policy.sh
  trinket_host_admit "$PWD/Scripts/run-simulator.sh" "${TRINKET_ENTRY_ARGS[@]+"${TRINKET_ENTRY_ARGS[@]}"}" || exit $?
fi

INSPECTION_REVISION="$(git rev-parse HEAD 2>/dev/null || true)"

# shellcheck source=run-env.sh
source ./Scripts/run-env.sh
trinket_run_env_init
trinket_run_env_print

# shellcheck source=build-freshness.sh
source ./Scripts/build-freshness.sh
prepare_generated_inputs "$RESULTS_DIR"

# shellcheck source=ensure-simulator.sh
source ./Scripts/ensure-simulator.sh
trinket_sim_slot_ensure
if [[ "${TRINKET_ISOLATE:-}" != "1" ]]; then
  trinket_shared_sim_lease_acquire
fi

# shellcheck source=xcode-runner.sh
source ./Scripts/xcode-runner.sh
# shellcheck source=lib/app-build.sh
source ./Scripts/lib/app-build.sh
# shellcheck source=lib/tempdir.sh
source Scripts/lib/tempdir.sh
trinket_set_app_xcodebuild_args "$DERIVED_DATA_PATH"
# Playing the game needs neither coverage counters nor coverage mapping.
TRINKET_APP_XCODEBUILD_ARGS+=(ENABLE_CODE_COVERAGE=NO)
# Compile against a generic destination so xcodebuild does not boot/show a
# concrete simulator. Quiet logs go under TestResults/raw/; print a heartbeat
# so a warm rebuild is not mistaken for a hang.
echo "Building Trinket (quiet; log in $RESULTS_DIR/raw/)..."
python3 Scripts/build-metadata.py invalidate "$RESULTS_DIR" smoke
xcode_runner_run --label "run-simulator" --quiet -- \
  xcodebuild build "${TRINKET_APP_XCODEBUILD_ARGS[@]}"

if [[ ! -s "${XCODE_RUNNER_LOG_PATH:-}" ]] \
  || ! APP_PATH="$(python3 Scripts/resolve-built-app.py "$XCODE_RUNNER_LOG_PATH")"; then
  # A completely up-to-date build may not emit a task naming the app. Retain
  # the authoritative settings query for missing or ambiguous build output.
  BUILD_SETTINGS_PATH="$(mktemp "$RESULTS_DIR/run-simulator-settings.XXXXXX")"
  trinket_temp_track "$BUILD_SETTINGS_PATH" "$BUILD_SETTINGS_PATH.log"
  if ! TRINKET_XCODE_WALL_TIMEOUT_SECONDS=60 TRINKET_XCODE_IDLE_TIMEOUT_SECONDS=0 \
    xcode_runner_execute_watched "$BUILD_SETTINGS_PATH.log" "" \
    bash -c 'output=$1; shift; exec "$@" > "$output"' _ "$BUILD_SETTINGS_PATH" \
    xcodebuild -showBuildSettings -json "${TRINKET_APP_XCODEBUILD_ARGS[@]}"; then
    echo "error: could not resolve Trinket build settings; output: $BUILD_SETTINGS_PATH; log: $BUILD_SETTINGS_PATH.log" >&2
    trinket_temp_untrack "$BUILD_SETTINGS_PATH" "$BUILD_SETTINGS_PATH.log"
    exit 1
  fi
  if ! APP_PATH="$(python3 - "$BUILD_SETTINGS_PATH" <<'PYSETTINGS'
import json
import pathlib
import sys

try:
    settings = json.loads(pathlib.Path(sys.argv[1]).read_text())
    targets = [entry["buildSettings"] for entry in settings if entry.get("target") == "Trinket"]
    if len(targets) != 1:
        raise ValueError("expected exactly one Trinket app target")
    target = targets[0]
    directory = target.get("TARGET_BUILD_DIR")
    product = target.get("FULL_PRODUCT_NAME")
    if not directory or not product or not product.endswith(".app"):
        raise ValueError("Trinket target lacks TARGET_BUILD_DIR or an app FULL_PRODUCT_NAME")
    app = pathlib.Path(directory) / product
    if not app.is_dir() or not (app / "Info.plist").is_file():
        raise ValueError(f"built app or Info.plist missing: {app}")
    print(app)
except (OSError, ValueError, KeyError, TypeError) as error:
    raise SystemExit(f"error: could not resolve built Trinket app: {error}") from error
PYSETTINGS
)"; then
    echo "Build settings retained: $BUILD_SETTINGS_PATH" >&2
    trinket_temp_untrack "$BUILD_SETTINGS_PATH" "$BUILD_SETTINGS_PATH.log"
    exit 1
  fi
fi

if [[ -n "${TRINKET_SIMULATOR_NAME:-}" ]]; then
  echo "Build succeeded. Preparing $TRINKET_SIMULATOR_NAME..."
else
  echo "Build succeeded. Preparing Trinket Run..."
fi
ensure_test_simulator

# Read the identifier from the product that was just built so project.yml and
# this launcher cannot silently drift apart.
BUNDLE_ID="$(python3 - "$APP_PATH/Info.plist" <<'PY'
import plistlib
import sys

with open(sys.argv[1], "rb") as handle:
    value = plistlib.load(handle).get("CFBundleIdentifier")
if not isinstance(value, str) or not value:
    raise SystemExit("built app Info.plist has no CFBundleIdentifier")
print(value)
PY
)"

# Prefer simctl ui appearance (no SpringBoard restart). Fall back to defaults write
# only if appearance is unsupported; avoid killall SpringBoard on the warm path.
current_appearance="$(xcrun simctl ui "$SIMULATOR_UDID" appearance 2>/dev/null || true)"
if [[ "$current_appearance" != "dark" ]]; then
  if ! xcrun simctl ui "$SIMULATOR_UDID" appearance dark >/dev/null 2>&1; then
    xcrun simctl spawn "$SIMULATOR_UDID" defaults write com.apple.UIKit UIUserInterfaceStyle -int 2 2>/dev/null || true
  fi
fi

echo "Installing $BUNDLE_ID..."
xcrun simctl terminate "$SIMULATOR_UDID" "$BUNDLE_ID" 2>/dev/null || true
# Let install replace an existing app; forced uninstall rewrites ~100MB+ every Run.
xcrun simctl install "$SIMULATOR_UDID" "$APP_PATH"
# Installing a normal app bundle replaces the XCTest-installed app container, so
# invalidate test-without-building stamps that depend on that simulator state.
rm -f "$DERIVED_DATA_PATH"/TestResults/.last-build-*.stamp 2>/dev/null || true

# Resolve the device UI from the selected Xcode instead of a stale Launch Services
# registration left behind by an Xcode replacement. Xcode 27 uses Device Hub.
SIMULATOR_DEVELOPER_DIR="${DEVELOPER_DIR:-$(xcode-select -p)}"
if [[ -d "$SIMULATOR_DEVELOPER_DIR/Contents/Developer" ]]; then
  SIMULATOR_DEVELOPER_DIR="$SIMULATOR_DEVELOPER_DIR/Contents/Developer"
fi
SIMULATOR_APP_PATH="$(dirname "$SIMULATOR_DEVELOPER_DIR")/Applications/DeviceHub.app"
SIMULATOR_APP_NAME="Device Hub"
if [[ ! -d "$SIMULATOR_APP_PATH" ]]; then
  SIMULATOR_APP_PATH="$SIMULATOR_DEVELOPER_DIR/Applications/Simulator.app"
  SIMULATOR_APP_NAME="Simulator"
fi
SIMULATOR_UI_OPENED=0
if [[ -d "$SIMULATOR_APP_PATH" ]]; then
  if [[ "$SIMULATOR_APP_NAME" == "Device Hub" ]]; then
    if open -a "$SIMULATOR_APP_PATH"; then SIMULATOR_UI_OPENED=1; fi
  elif open -a "$SIMULATOR_APP_PATH" --args -CurrentDeviceUDID "$SIMULATOR_UDID"; then
    SIMULATOR_UI_OPENED=1
  fi
fi
if [[ "$SIMULATOR_UI_OPENED" == "0" ]]; then
  echo "warning: could not open $SIMULATOR_APP_NAME at $SIMULATOR_APP_PATH; launching headlessly" >&2
fi
LAUNCH_DEADLINE=$((SECONDS + 20))
until xcrun simctl launch --terminate-running-process \
  "$SIMULATOR_UDID" "$BUNDLE_ID" -- "${LAUNCH_ARGS[@]}"
do
  if (( SECONDS >= LAUNCH_DEADLINE )); then
    echo "error: simctl launch failed for $BUNDLE_ID" >&2
    echo "  Simulator UDID: $SIMULATOR_UDID ($TRINKET_SIMULATOR_NAME)" >&2
    xcrun simctl list devices "$SIMULATOR_UDID" -j 2>/dev/null | trinket_simctl_json state-for-udid "$SIMULATOR_UDID" 2>/dev/null | sed 's/^/  sim state: /' >&2 || true
    pgrep -a Simulator 2>&1 | sed 's/^/  /' >&2 || echo "  Simulator.app not running" >&2
    exit 1
  fi
  sleep 0.4
done
echo "Launched $BUNDLE_ID on $TRINKET_SIMULATOR_NAME ($SIMULATOR_UDID)."
if [[ "$SIMULATOR_UI_OPENED" == "1" ]]; then
  echo "Opened $SIMULATOR_APP_NAME. Select $TRINKET_SIMULATOR_NAME ($SIMULATOR_UDID) and confirm its screen before interacting."
fi

if [[ "$INSPECT" == "1" ]]; then
  printf 'Inspection ready: %s (%s)\nApp: %s\nProduct: %s\n' \
    "$TRINKET_SIMULATOR_NAME" "$SIMULATOR_UDID" "$BUNDLE_ID" "$APP_PATH"
  echo "Device UI: $SIMULATOR_APP_NAME ($SIMULATOR_APP_PATH)"
  echo "Lease held by this process. Use native Xcode device tools when available, otherwise Computer Use."
  echo "Commands: status, capture, relaunch [app arguments], native, event <Xcode command>, stop. This terminal owns native session cleanup."
  # Waiting on the controller lets Bash handle cancellation immediately. It closes
  # its native session before the EXIT trap releases the simulator lease.
  trinket_inspection_cancel() {
    local status="$1"
    trap '' INT TERM
    if [[ -n "$INSPECTION_PID" ]]; then
      # A signal landing between fork and exec is lost, so repeat it until the
      # controller exits. It ignores repeats once its own cleanup has started.
      while kill -TERM "$INSPECTION_PID" 2>/dev/null; do sleep 0.1; done
      wait "$INSPECTION_PID" 2>/dev/null || true
    fi
    exit "$status"
  }
  INSPECTION_PID=""
  trap 'trinket_inspection_cancel 130' INT
  trap 'trinket_inspection_cancel 143' TERM
  python3 -c 'from Scripts.internal.inspection import main; raise SystemExit(main())' \
    "$SIMULATOR_UDID" "$TRINKET_SIMULATOR_NAME" "$APP_PATH" "$INSPECTION_REVISION" "$SIMULATOR_APP_PATH" "${LAUNCH_ARGS[@]}" <&0 &
  INSPECTION_PID=$!
  wait "$INSPECTION_PID"
  echo "Inspection finished; releasing this process's lease."
fi
