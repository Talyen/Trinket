#!/usr/bin/env bash
set -euo pipefail

# All simctl JSON queries go through lib/simctl.sh's trinket_simctl_json when
# this file is sourced after run-env.sh (every production caller). Standalone
# sourcing keeps working via the sibling simctl_json.py next to this file.
if ! command -v trinket_simctl_json >/dev/null 2>&1; then
  trinket_simctl_json() {
    python3 "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/simctl_json.py" "$@"
  }
fi

# Creates, boots, and verifies an iOS Simulator for xcodebuild test runs.
# When sourced, sets:
#   SIMULATOR_NAME
#   SIMULATOR_UDID
#   SIMULATOR_DESTINATION   e.g. platform=iOS Simulator,id=...

SIMULATOR_NAME="${TRINKET_SIMULATOR_NAME:-Trinket Run}"
SIMULATOR_BOOT_TIMEOUT_SECONDS="${TRINKET_SIMULATOR_BOOT_TIMEOUT_SECONDS:-150}"

# Canonical shutdown wait lives in lib/simctl.sh (sourced via run-env.sh).
shutdown_and_wait_simulator() {
  local target_udid="$1"
  [[ -n "$target_udid" ]] || return 0
  trinket_sim_shutdown_wait "$target_udid"
}

discard_simulator() {
  local target_udid="${1:-${SIMULATOR_UDID:-}}"
  [[ -n "$target_udid" ]] || return 0
  shutdown_and_wait_simulator "$target_udid" || return 1
  xcrun simctl delete "$target_udid" 2>/dev/null || return 1
  SIMULATOR_UDID=""
}

list_simulator_devices() {
  if [[ "${GITHUB_ACTIONS:-}" != true ]]; then
    xcrun simctl list devices "$@" 2>/dev/null
    return
  fi
  python3 - "$@" <<'PY_INVENTORY'
import subprocess
import sys

try:
    result = subprocess.run(["xcrun", "simctl", "list", "devices", *sys.argv[1:]], timeout=30)
    sys.exit(result.returncode)
except subprocess.TimeoutExpired:
    sys.exit("Simulator inventory timed out after 30s")
PY_INVENTORY
}

simulator_udid_for_name() {
  list_simulator_devices available -j \
    | trinket_simctl_json udid-for-name "$1" 2>/dev/null || true
}

rename_legacy_shared_simulator_if_needed() {
  [[ "$SIMULATOR_NAME" == "Trinket Run" ]] || return 0
  local existing_udid legacy_udid
  existing_udid="$(simulator_udid_for_name "Trinket Run")"
  [[ -z "$existing_udid" ]] || return 0
  legacy_udid="$(simulator_udid_for_name "Trinket CI")"
  [[ -n "$legacy_udid" ]] || return 0
  echo "Renaming simulator 'Trinket CI' → 'Trinket Run' (human run / local tests; not GitHub CI)."
  xcrun simctl rename "$legacy_udid" "Trinket Run" || true
}

resolve_or_create_simulator() {
  if [[ -n "${TRINKET_SIM_DEVICE_TYPE:-}" || -n "${TRINKET_SIM_OS_MAJOR:-}" || -n "${TRINKET_SIM_OS_VERSION:-}" ]]; then
    local profile_selection profile_type profile_runtime profile_existing owned_existing
    # Validate availability before touching the simulator owned by this lease.
    profile_selection="$(python3 Scripts/coverage_profiles.py resolve --name "$SIMULATOR_NAME")" || return 1
    IFS=$'\t' read -r profile_type profile_runtime profile_existing <<< "$profile_selection"
    if [[ -n "$profile_existing" ]]; then
      SIMULATOR_UDID="$profile_existing"
      return 0
    fi
    owned_existing="$(simulator_udid_for_name "$SIMULATOR_NAME")"
    if [[ -n "$owned_existing" ]]; then
      [[ -n "${TRINKET_SIM_SLOT_PATH:-}" && "${TRINKET_ISOLATE:-}" == "1" ]] || {
        echo "Explicit profile replacement requires a managed isolated lease." >&2; return 1;
      }
      discard_simulator "$owned_existing" || return 1
    fi
    SIMULATOR_UDID="$(xcrun simctl create "$SIMULATOR_NAME" "$profile_type" "$profile_runtime")" || return 1
    return 0
  fi
  rename_legacy_shared_simulator_if_needed
  SIMULATOR_UDID="$(simulator_udid_for_name "$SIMULATOR_NAME")"
  if [[ -z "${SIMULATOR_UDID:-}" && "$SIMULATOR_NAME" == "Trinket Run" ]]; then
    SIMULATOR_UDID="$(simulator_udid_for_name "Trinket CI")"
    if [[ -n "${SIMULATOR_UDID:-}" ]]; then
      echo "Using legacy simulator name 'Trinket CI' as Trinket Run ($SIMULATOR_UDID)."
    fi
  fi

  if [[ -n "${SIMULATOR_UDID:-}" ]]; then
    echo "Using existing simulator: $SIMULATOR_NAME ($SIMULATOR_UDID)"
    return 0
  fi

  echo "Creating new simulator named '$SIMULATOR_NAME'..."

  local resolved
  resolved="$(python3 - "$SIMULATOR_NAME" "$(dirname "${BASH_SOURCE[0]}")" <<'PY'
import json, os, subprocess, sys

def simctl_json(*args):
    return json.loads(subprocess.check_output(["xcrun", "simctl", *args], text=True, timeout=30))

devices_payload = simctl_json("list", "devices", "available", "-j")
runtimes_payload = simctl_json("list", "runtimes", "available", "-j")

ios_runtimes = [
    r for r in runtimes_payload.get("runtimes", [])
    if r.get("platform") == "iOS" and r.get("isAvailable", True)
]
if not ios_runtimes:
    sys.exit(1)
# Sort newest-first by version, then build, so duplicate version entries
# (parallel runtime trains sharing one identifier) resolve deterministically.
ios_runtimes.sort(
    key=lambda r: (tuple(int(part) for part in r["version"].split(".")), r.get("buildversion", "")),
    reverse=True,
)
def types_for(runtime):
    types = {
        device["identifier"]: device["name"]
        for device in runtime.get("supportedDeviceTypes", [])
        if device.get("identifier") and device.get("name")
    }
    # Pre-created devices are reusable instances, not a complete type inventory.
    for device in devices_payload.get("devices", {}).get(runtime["identifier"], []):
        if device.get("deviceTypeIdentifier") and device.get("name"):
            types.setdefault(device["deviceTypeIdentifier"], device["name"])
    return types

preferred = ["iPhone 18 Pro", "iPhone 17 Pro", "iPhone 16 Pro", "iPhone 15 Pro"]
selected_runtime = ios_runtimes[0]
compatible_types = types_for(selected_runtime)
chosen_type_id = None
# Special-device runtimes can be newer than every conventional phone runtime.
# Default runs retain their Pro phone preference; explicit profiles select Duo.
for runtime in ios_runtimes:
    types = types_for(runtime)
    chosen_type_id = next((type_id for name in preferred for type_id, label in types.items()
                           if name in label), None)
    if not chosen_type_id:
        chosen_type_id = next((type_id for type_id, label in types.items()
                               if "iPhone" in label and "Pro" in label), None)
    if chosen_type_id:
        selected_runtime = runtime
        compatible_types = types
        break

runtime_id = selected_runtime["identifier"]
runtime_build = selected_runtime.get("buildversion", "?")
compatible_devices = devices_payload.get("devices", {}).get(runtime_id, [])

if not chosen_type_id:
    for type_id, comp_name in compatible_types.items():
        if "iPhone" in comp_name:
            chosen_type_id = type_id
            break

if not chosen_type_id and compatible_types:
    chosen_type_id = list(compatible_types.keys())[0]

if not chosen_type_id:
    sys.exit(1)

sim_name = sys.argv[1]
is_ci = os.environ.get("GITHUB_ACTIONS") == "true" or os.environ.get("CI") == "true"
existing_udid = None

if is_ci:
    for name in preferred:
        for d in compatible_devices:
            if name in d.get("name", "") and d.get("isAvailable", True):
                existing_udid = d.get("udid")
                chosen_type_id = d.get("deviceTypeIdentifier", chosen_type_id)
                break
        if existing_udid:
            break

if os.environ.get("GITHUB_ACTIONS") == "true":
    sys.path.insert(0, sys.argv[2])
    from coverage_profiles import warm_runtime_cache
    try:
        warm_runtime_cache(selected_runtime, stdout=sys.stderr)
    except subprocess.TimeoutExpired as error:
        sys.exit(f"Simulator dyld cache preparation timed out: {error}")

if existing_udid:
    subprocess.check_call(["xcrun", "simctl", "rename", existing_udid, sim_name], timeout=30)
    udid = existing_udid
else:
    udid = subprocess.check_output(["xcrun", "simctl", "create", sim_name, chosen_type_id, runtime_id], text=True, timeout=30).strip()

print(f"{udid}\t{chosen_type_id}\t{runtime_id}\t{runtime_build}")
PY
)"

  if [[ -z "${resolved:-}" || "$resolved" != *$'\t'* ]]; then
    echo "Error: Failed to resolve and create compatible simulator." >&2
    return 1
  fi

  SIMULATOR_UDID="${resolved%%$'\t'*}"
  local rest="${resolved#*$'\t'}"
  local dev_type_id="${rest%%$'\t'*}"
  rest="${rest#*$'\t'}"
  local rt_id="${rest%%$'\t'*}"
  local rt_build="${rest#*$'\t'}"

  echo "Created simulator: $SIMULATOR_NAME ($SIMULATOR_UDID) using type $dev_type_id and runtime $rt_id (build $rt_build)"
}

boot_simulator() {
  trinket_watch_agent_simulator
  echo "Booting $SIMULATOR_NAME ($SIMULATOR_UDID)..."
  # -b owns both boot and readiness, including the already-booted case.
  # Avoid global device inventory while first-boot migration is still settling.
  xcrun simctl bootstatus "$SIMULATOR_UDID" -b &
  local boot_pid=$!
  local started_at=$SECONDS
  while kill -0 "$boot_pid" 2>/dev/null && (( SECONDS - started_at < SIMULATOR_BOOT_TIMEOUT_SECONDS )); do
    sleep 1
  done
  if kill -0 "$boot_pid" 2>/dev/null; then
    local signal_children=()
    trinket_lock_collect_children "$boot_pid"
    signal_children+=("$boot_pid")
    kill -KILL "${signal_children[@]}" 2>/dev/null || true
    wait "$boot_pid" 2>/dev/null || true
    echo "Error: Simulator boot timed out after ${SIMULATOR_BOOT_TIMEOUT_SECONDS}s" >&2
    return 1
  fi
  wait "$boot_pid" 2>/dev/null || {
    echo "Error: Simulator boot failed" >&2
    return 1
  }
  # Treat Apple's exit status as authoritative. Console status numbers and
  # migration messages are diagnostics; XCTest proves the actual launch session.
  echo "$SIMULATOR_NAME ($SIMULATOR_UDID) booted successfully."
}

simulator_matches_name() {
  local udid="$1"
  local expected_name="$2"
  local actual_name
  actual_name="$(list_simulator_devices "$udid" -j \
    | trinket_simctl_json name-for-udid "$udid" 2>/dev/null || true)"
  [[ -n "$actual_name" && "$actual_name" == "$expected_name" ]]
}

# Ordered recovery for an unhealthy device: graceful shutdown (with real
# headroom), erase, boot. Erase failures surface loudly instead of being
# swallowed into a silent recreate cascade.
erase_and_boot_simulator() {
  echo "Erasing simulator as recovery: $SIMULATOR_NAME ($SIMULATOR_UDID)"
  shutdown_and_wait_simulator "$SIMULATOR_UDID" || return 1
  if ! xcrun simctl erase "$SIMULATOR_UDID"; then
    echo "warning: simctl erase failed for $SIMULATOR_UDID; falling back to recreate" >&2
    return 1
  fi
  boot_simulator
}

# Preserve the test budget before admitting another CI recovery boot.
# Each admitted operation retains its own watchdog.
simulator_recovery_has_time() {
  if [[ -n "${simulator_setup_deadline:-}" ]] && (( SECONDS + SIMULATOR_BOOT_TIMEOUT_SECONDS > simulator_setup_deadline )); then
    echo "Error: Simulator preparation exhausted its CI recovery window; retry on a healthy runner." >&2
    return 1
  fi
}

trinket_ci_prepared_simulator_identity() {
  local lease_pid lease_run lease_details
  [[ "${GITHUB_ACTIONS:-}" == true && "${TRINKET_CI_ADAPTIVE:-}" == 1 && "${TRINKET_ISOLATE:-}" == 1 &&
     -n "${GITHUB_RUN_ID:-}" && -n "${TRINKET_RUN_ID:-}" && -n "${SIMULATOR_UDID:-}" &&
     -n "${TRINKET_SIM_SLOT_OWNER_PID:-}" && -f "${TRINKET_SIM_SLOT_PATH:-}" ]] || return 1
  read -r lease_pid lease_run lease_details < "$TRINKET_SIM_SLOT_PATH" || return 1
  [[ "$lease_pid" =~ ^[0-9]+$ && "$lease_pid" == "${TRINKET_SIM_SLOT_OWNER_PID%%:*}" &&
     "$lease_run" == "$TRINKET_RUN_ID" ]] || return 1
  printf '%s\n' "$GITHUB_RUN_ID|${GITHUB_RUN_ATTEMPT:-}|$TRINKET_RUN_ID|$TRINKET_SIM_SLOT_PATH|$lease_pid|$lease_run|$lease_details|${TRINKET_SIMULATOR_NAME:-Trinket Run}|$SIMULATOR_UDID|${TRINKET_SIM_DEVICE_TYPE:-}|${TRINKET_SIM_OS_MAJOR:-}|${TRINKET_SIM_OS_VERSION:-}|${TRINKET_SIM_OS_BUILD:-}|${DEVELOPER_DIR:-}|${XCODE_BUILD:-}"
}

ensure_test_simulator() {
  local force="${1:-}"
  local attempt=1
  local max_attempts=2
  local simulator_setup_deadline=""
  if [[ "${GITHUB_ACTIONS:-}" == "true" ]]; then
    max_attempts=3
    local setup_window="${TRINKET_CI_SIMULATOR_SETUP_WINDOW_SECONDS:-720}"
    if [[ ! "$setup_window" =~ ^[1-9][0-9]*$ ]]; then
      echo "Error: CI simulator setup window must be a positive number of seconds." >&2
      return 1
    fi
    simulator_setup_deadline=$((SECONDS + setup_window))
    # TRINKET_-prefixed knob controls SIMULATOR_BOOT_TIMEOUT_SECONDS (150 default -> 300 on CI).
    if [[ "${TRINKET_SIMULATOR_BOOT_TIMEOUT_SECONDS:-}" == "" ]]; then
      SIMULATOR_BOOT_TIMEOUT_SECONDS=300
    fi
  fi
  local owned_name="${TRINKET_SIMULATOR_NAME:-Trinket Run}"
  # A busy device is an admission decision, never a boot failure. Keep this
  # outside the erase/recreate loop, including for forced recovery.
  if [[ "${TRINKET_ISOLATE:-}" == 1 ]] && trinket_single_simulator; then
    python3 "$(trinket_run_env_repo_root)/Scripts/simulator-idle-cleanup.py" --before-agent "$owned_name" || return 75
  fi
  local prepared_identity="" reuse_prepared=false
  prepared_identity="$(trinket_ci_prepared_simulator_identity)" || prepared_identity=""
  if [[ -z "$force" && -n "$prepared_identity" && "${TRINKET_CI_PREPARED_SIMULATOR_IDENTITY:-}" == "$prepared_identity" ]]; then
    reuse_prepared=true
  fi
  unset TRINKET_CI_PREPARED_SIMULATOR_IDENTITY

  # Never shut down or delete a device that does not belong to this run's
  # name. Resolve the actual UDID metadata instead of trusting a caller's
  # cached name. Nested CI callers may reuse the same verified lease/profile;
  # bootstatus still checks readiness without another global runtime inventory.
  if [[ "$reuse_prepared" != true && -n "${SIMULATOR_UDID:-}" ]] && ! simulator_matches_name "$SIMULATOR_UDID" "$owned_name"; then
    echo "Warning: ignoring foreign or unknown simulator $SIMULATOR_UDID; using $owned_name." >&2
    SIMULATOR_UDID=""
  fi
  SIMULATOR_NAME="$owned_name"

  if [[ "$reuse_prepared" != true ]] && [[ -n "${TRINKET_SIM_DEVICE_TYPE:-}" || -n "${TRINKET_SIM_OS_MAJOR:-}" || -n "${TRINKET_SIM_OS_VERSION:-}" ]]; then
    resolve_or_create_simulator || return 1
  fi

  if [[ "${GITHUB_ACTIONS:-}" == true && "${TRINKET_CI_ADAPTIVE:-}" == 1 ]]; then
    if [[ -z "${SIMULATOR_UDID:-}" ]]; then resolve_or_create_simulator || return 1; fi
    if boot_simulator; then
      SIMULATOR_DESTINATION="platform=iOS Simulator,id=$SIMULATOR_UDID"
      prepared_identity="$(trinket_ci_prepared_simulator_identity)" || prepared_identity=""
      if [[ -n "$prepared_identity" ]]; then
        # Nested wrappers need the verified device as well as its receipt.
        export SIMULATOR_UDID SIMULATOR_DESTINATION
        export TRINKET_CI_PREPARED_SIMULATOR_IDENTITY="$prepared_identity"
      fi
      return 0
    fi
    echo '[ci capability unavailable] Installed simulator did not complete boot; retaining its diagnostics.' >&2
    return 78
  fi

  if [[ -z "$force" && -n "${SIMULATOR_UDID:-}" ]] && boot_simulator; then
    SIMULATOR_DESTINATION="platform=iOS Simulator,id=$SIMULATOR_UDID"
    return 0
  fi

  while (( attempt <= max_attempts )); do
    simulator_recovery_has_time || return 1
    if [[ -n "${SIMULATOR_UDID:-}" ]] && erase_and_boot_simulator; then
      SIMULATOR_DESTINATION="platform=iOS Simulator,id=$SIMULATOR_UDID"
      echo "Simulator ready after erase: $SIMULATOR_DESTINATION"
      return 0
    fi
    if [[ "${GITHUB_ACTIONS:-}" == "true" && "$attempt" -gt 1 ]]; then
      echo "::warning title=Simulator infrastructure retry::Cold boot failed; retrying after erase/recreate (attempt $attempt/$max_attempts)."
    fi
    simulator_recovery_has_time || return 1
    if [[ -n "${SIMULATOR_UDID:-}" ]]; then discard_simulator || return 1; fi
    if resolve_or_create_simulator && boot_simulator; then
      SIMULATOR_DESTINATION="platform=iOS Simulator,id=$SIMULATOR_UDID"
      echo "Simulator ready: $SIMULATOR_DESTINATION"
      return 0
    fi
    ((attempt++))
  done

  echo "Error: Simulator setup failed after ${max_attempts} attempts." >&2
  return 1
}

ensure_test_simulator_logged() {
  local results_dir="${TRINKET_SIMULATOR_LOG_DIR:-${RESULTS_DIR:-}}"
  if [[ -z "$results_dir" ]]; then
    ensure_test_simulator "$@"
    return
  fi

  mkdir -p "$results_dir"
  ensure_test_simulator "$@" > >(tee -a "$results_dir/simulator.log") 2>&1
}
