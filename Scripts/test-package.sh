#!/usr/bin/env bash
set -euo pipefail
TRINKET_ENTRY_ARGS=("$@")

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR/.."

# Must match Scripts/build-for-testing.sh so CI --no-build restores the same products.
# shellcheck source=run-env.sh
source "$SCRIPT_DIR/run-env.sh"

# shellcheck source=build-freshness.sh
source "$SCRIPT_DIR/build-freshness.sh"
# shellcheck source=xcode-runner.sh
source "$SCRIPT_DIR/xcode-runner.sh"
source "$SCRIPT_DIR/lib/app-build.sh"

ACTION="test"
DESTINATION=""
PACKAGES=()
QUIET=true
VERBOSE=false
DEFER_TERMINAL_OUTPUT=false
REPORT_PREFIX=""
INCLUDE_BALANCE_SWEEP_TESTS=false
DID_ENSURE_SIMULATOR=false
ITERATIONS=""
RUN_UNTIL_FAILURE=false
SUITE_FILTER_MODE=""
TEST_SUITE=""
TEST_TARGET=""

usage() {
  cat <<'USAGE'
Usage: ./Scripts/test-package.sh [--no-build] [--build-for-testing] [--destination DESTINATION] [--verbose] [--quiet] [--include-balance-sweep-tests] [--iterations COUNT] [--run-tests-until-failure] <Package> [Package...]

--only-suite NAME or --skip-suite NAME selects disjoint Swift Testing suites
within one package. Use TARGET/NAME to select a different test target; otherwise
the package's main test target is used. Generic compilation and multiple-package
calls reject these filters.

Runs Swift package test schemes from inside their package directories, allocating
a unique result bundle for each invocation so repeated runs do not collide.

When multiple packages are passed, builds/tests run in parallel using per-package
DerivedData tenants (same model as `test.sh unit`), with SYMROOT/OBJROOT pinned
into each tenant so SPM schemes do not share Packages/.DerivedData/build.db.

--destination accepts iOS Simulator destinations only (including name or UUID overrides).
It cannot be combined with --build-for-testing.
--build-for-testing compiles each package scheme against a generic simulator destination
and stamps package_<name> so later --no-build runs can reuse the products. BattleEngine
balance-sweep tests are skipped by default; pass --include-balance-sweep-tests for a
one-off balance-tool test run.
--iterations repeats test execution COUNT times (e.g. for reproducibility).
--run-tests-until-failure repeats tests until a failure occurs (defaults to 10 iterations when --iterations is omitted).
TRINKET_SERIAL_TESTS=1 serializes test execution (diagnosing stack-pressure
crashes); TRINKET_PACKAGE_TEST_JOBS=1 serializes across packages.

Packages:
USAGE
  printf '  %s\n' "${TRINKET_TEST_PACKAGES[@]}"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    no-build|--no-build)
      ACTION="test-without-building"
      shift
      ;;
    --build-for-testing|build-for-testing)
      ACTION="build-for-testing"
      shift
      ;;
    --destination)
      if [[ $# -lt 2 || -z "$2" ]]; then
        echo "--destination requires a value." >&2
        usage >&2
        exit 1
      fi
      DESTINATION="$2"
      shift 2
      ;;
    --defer-terminal-output)
      DEFER_TERMINAL_OUTPUT=true
      shift
      ;;
    --report-prefix)
      if [[ $# -lt 2 ]]; then
        echo "--report-prefix requires a value." >&2
        usage >&2
        exit 1
      fi
      REPORT_PREFIX="$2"
      shift 2
      ;;
    --only-suite|--skip-suite)
      if [[ -n "$SUITE_FILTER_MODE" || ! "${2:-}" =~ ^([A-Za-z_][A-Za-z0-9_]*/)?[A-Za-z_][A-Za-z0-9_]*$ ]]; then
        echo "Choose one --only-suite or --skip-suite with a suite or target/suite identifier." >&2
        exit 2
      fi
      SUITE_FILTER_MODE="${1#--}"
      TEST_SUITE="${2##*/}"
      if [[ "$2" == */* ]]; then TEST_TARGET="${2%%/*}"; fi
      shift 2
      ;;
    --include-balance-sweep-tests)
      INCLUDE_BALANCE_SWEEP_TESTS=true
      shift
      ;;
    --iterations)
      if [[ $# -lt 2 || ! "$2" =~ ^[1-9][0-9]*$ ]]; then
        echo "--iterations requires a positive integer." >&2
        usage >&2
        exit 1
      fi
      ITERATIONS="$2"
      shift 2
      ;;
    --run-tests-until-failure)
      RUN_UNTIL_FAILURE=true
      shift
      ;;
    --help|-h)
      usage
      exit 0
      ;;
    -*)
      if trinket_args_quiet_verbose "$1"; then shift; continue; fi
      echo "Unknown argument: $1" >&2
      exit 1
      ;;
    *)
      if trinket_args_quiet_verbose "$1"; then shift; continue; fi
      PACKAGES+=("$1")
      shift
      ;;
  esac
done

if [[ ${#PACKAGES[@]} -eq 0 ]]; then
  usage >&2
  exit 1
fi

if [[ -n "$SUITE_FILTER_MODE" ]] && { (( ${#PACKAGES[@]} != 1 )) || [[ "$ACTION" == build-for-testing ]]; }; then
  echo "Suite filters require one package and a test action." >&2
  exit 2
fi

validated_packages=()
for package in "${PACKAGES[@]}"; do
  valid=false
  for candidate in "${TRINKET_TEST_PACKAGES[@]}"; do
    if [[ "$candidate" == "$package" ]]; then valid=true; break; fi
  done
  if [[ "$valid" != true ]]; then
    echo "Unknown package: $package" >&2
    usage >&2
    exit 1
  fi
  for candidate in "${validated_packages[@]-}"; do
    if [[ "$candidate" == "$package" ]]; then
      echo "Duplicate package: $package" >&2
      exit 1
    fi
  done
  validated_packages+=("$package")
done

if [[ "$ACTION" == "build-for-testing" ]]; then
  if [[ -n "$ITERATIONS" || "$RUN_UNTIL_FAILURE" == "true" ]]; then
    echo "Repetition options cannot be combined with --build-for-testing." >&2
    exit 1
  fi
fi

if [[ "$RUN_UNTIL_FAILURE" == "true" && -z "$ITERATIONS" ]]; then
  ITERATIONS=10
fi

if [[ -n "$DESTINATION" ]]; then
  if [[ "$ACTION" == "build-for-testing" ]]; then
    echo "--destination cannot be combined with --build-for-testing." >&2
    exit 1
  fi
  IFS=',' read -r -a destination_fields <<< "$DESTINATION"
  for field in "${destination_fields[@]}"; do
    if [[ "$field" =~ ^[[:space:]]*(generic/)?platform[[:space:]]*=(.*)$ ]]; then
      platform="${BASH_REMATCH[2]}"
      platform="${platform#"${platform%%[![:space:]]*}"}"
      platform="${platform%"${platform##*[![:space:]]}"}"
      if [[ "$platform" != "iOS Simulator" ]]; then
        echo "--destination supports only platform=iOS Simulator; received: $platform" >&2
        exit 1
      fi
    fi
  done
fi

source Scripts/lib/verification-policy.sh
trinket_require_heavy_verification "Simulator package tests" || exit $?
trinket_host_admit "$PWD/Scripts/test-package.sh" "${TRINKET_ENTRY_ARGS[@]+"${TRINKET_ENTRY_ARGS[@]}"}" || exit $?

phase_started="$(python3 Scripts/phase-timing.py begin)"
trinket_run_env_init
python3 Scripts/phase-timing.py end environment "$phase_started" package-runner

# Xcode may omit the run file. In that case keep the ordinary incremental
# test action. The no-build path below also enforces the package input stamp.
if [[ "${TRINKET_STATE_CONTRACT_STATUS:-}" == 0 && "$ACTION" == test &&
      "$SUITE_FILTER_MODE" == skip-suite && "$TEST_SUITE" == FullGameStoreTests &&
      "${PACKAGES[0]}" == TrinketAppState ]] &&
   compgen -G "$(package_derived_data_path TrinketAppState)/Build/Products/*.xctestrun" >/dev/null; then
  ACTION=test-without-building
fi

# shellcheck source=ensure-simulator.sh
source "$SCRIPT_DIR/ensure-simulator.sh"
trinket_sim_slot_ensure

# build-for-testing compiles against a generic simulator destination, so no
# concrete simulator is needed and none should be booted for it.
if [[ "$ACTION" != "build-for-testing" ]]; then
  if [[ -z "$DESTINATION" ]]; then
    if [[ "${TRINKET_ISOLATE:-}" != "1" ]]; then
      trinket_shared_sim_lease_acquire
    fi
    phase_started="$(python3 Scripts/phase-timing.py begin)"
    ensure_test_simulator_logged
    python3 Scripts/phase-timing.py end simulator "$phase_started" package-runner
    DESTINATION="$SIMULATOR_DESTINATION"
    DID_ENSURE_SIMULATOR=true
  fi
  if [[ "$DID_ENSURE_SIMULATOR" == "true" ]]; then
    trinket_run_env_install_self_clean
  fi
fi

if [[ "$ACTION" != "build-for-testing" ]]; then trinket_track_test_guests; fi

mkdir -p "$RESULTS_DIR"
if [[ "$ACTION" != "test-without-building" ]]; then
  prepare_generated_inputs "$RESULTS_DIR"
fi

run_one_package() {
  local package="$1"
  local defer_output="${2:-false}"
  local scheme
  local package_report_prefix=""
  local invocation_id
  local result_bundle
  local log_file
  local package_dd
  local package_test_filters=()
  local package_status=0
  local runner_args=()
  local xcodebuild_args=()

  scheme="$(package_test_scheme "$package")"
  if [[ -n "$REPORT_PREFIX" ]]; then
    package_report_prefix="${REPORT_PREFIX}-${package}"
  fi
  xcode_runner_prepare "$package" "$RESULTS_DIR" "$package_report_prefix"
  invocation_id="$XCODE_RUNNER_INVOCATION_ID"
  result_bundle="$XCODE_RUNNER_RESULT_BUNDLE_PATH"
  log_file="$XCODE_RUNNER_LOG_PATH"
  package_report_prefix="$XCODE_RUNNER_REPORT_PREFIX"
  if [[ -n "${TRINKET_PACKAGE_OUTPUT_ROOT:-}" ]]; then
    printf '%s\n' "$package_report_prefix" >"$TRINKET_PACKAGE_OUTPUT_ROOT/$package.report"
  fi
  package_dd="$(package_derived_data_path "$package")"
  mkdir -p "$package_dd"

  local test_target="${TEST_TARGET:-${package}Tests}"
  local target
  if [[ "$SUITE_FILTER_MODE" == only-suite ]]; then
    package_test_filters+=("-only-testing:$test_target/$TEST_SUITE")
  elif [[ "$SUITE_FILTER_MODE" == skip-suite ]]; then
    package_test_filters+=("-skip-testing:$test_target/$TEST_SUITE")
  fi

  if [[ "$package" == "BattleEngine" && "$INCLUDE_BALANCE_SWEEP_TESTS" == "false" ]]; then
    for target in BattleBalanceToolsTests BalanceSweepCLITests; do
      if [[ -z "$SUITE_FILTER_MODE" || "$test_target" != "$target" ]]; then
        package_test_filters+=("-skip-testing:$target")
      fi
    done
  fi

  if [[ "$ACTION" == "test-without-building" ]]; then
    if [[ ! -d "$package_dd/Build/Products" ]] || ! compgen -G "$package_dd/Build/Products/*.xctestrun" >/dev/null; then
      echo "Built products for $package are missing; run without --no-build first." >&2
      xcode_runner_write_manifest "$result_bundle" "$package_report_prefix" 1 "$package"
      return 1
    fi
    if assert_no_build_inputs_are_fresh \
      "$(build_stamp_path "$RESULTS_DIR" "package_$package")" \
      "package_$package"; then
      :
    else
      local freshness_status=$?
      # This is a wrapper/preflight failure rather than an Xcode invocation;
      # still leave a completion record so CI cannot mistake a partial unit
      # run for a clean pass.
      xcode_runner_write_manifest "$result_bundle" "$package_report_prefix" "$freshness_status" "$package"
      return "$freshness_status"
    fi
  fi

  if [[ "$defer_output" == "false" ]]; then
    if [[ "$ACTION" == "build-for-testing" ]]; then
      echo "Building $package package (build-for-testing)..."
    else
      echo "Running $package package tests..."
    fi
  fi
  runner_args=(
    --label "$package"
    --result-bundle "$result_bundle"
    --log "$log_file"
    --report-prefix "$package_report_prefix"
    --working-directory "$PWD/Packages/$package"
  )
  if [[ "$QUIET" == "true" ]]; then
    runner_args+=(--quiet)
  else
    runner_args+=(--verbose)
  fi
  if [[ "$defer_output" == "true" || "$DEFER_TERMINAL_OUTPUT" == "true" ]]; then
    runner_args+=(--defer-terminal-output)
  fi
  local scheme_destination="$DESTINATION"
  if [[ "$ACTION" == "build-for-testing" ]]; then
    # Generic compilation produces no test result bundle.
    scheme_destination='generic/platform=iOS Simulator'
  fi
  trinket_set_package_scheme_args "$scheme" iphonesimulator "$scheme_destination" "$package_dd"
  xcodebuild_args=(xcodebuild "$ACTION" "${TRINKET_PACKAGE_SCHEME_ARGS[@]}")
  if [[ "$ACTION" != "build-for-testing" ]]; then
    # Result bundles back test timing and failure diagnostics.
    xcodebuild_args+=(-resultBundlePath "$result_bundle")
    if [[ -n "$ITERATIONS" ]]; then
      xcodebuild_args+=(-test-iterations "$ITERATIONS")
    fi
    if [[ "$RUN_UNTIL_FAILURE" == "true" ]]; then
      xcodebuild_args+=(-run-tests-until-failure)
    fi
    # Opt-in serial execution for diagnosing stack-pressure crashes on small
    # worker-thread stacks; parallel remains the default.
    if [[ "${TRINKET_SERIAL_TESTS:-0}" == "1" ]]; then
      xcodebuild_args+=(-parallel-testing-enabled NO)
    fi
  fi
  trinket_set_local_simulator_architecture_args iphonesimulator Debug
  xcodebuild_args+=(-configuration Debug)
  if (( ${#TRINKET_LOCAL_SIMULATOR_ARCHITECTURE_ARGS[@]} )); then
    xcodebuild_args+=("${TRINKET_LOCAL_SIMULATOR_ARCHITECTURE_ARGS[@]}")
  fi
  # Test filters only apply to test / test-without-building.
  if [[ "$ACTION" != "build-for-testing" && ${#package_test_filters[@]} -gt 0 ]]; then
    xcodebuild_args+=("${package_test_filters[@]}")
  fi
  local package_wall=0
  if [[ "$ACTION" != "test-without-building" ]]; then
    begin_build_stamps "$RESULTS_DIR" "package_$package" || return $?
  fi
  phase_started="$(python3 Scripts/phase-timing.py begin)"
  SECONDS=0
  xcode_runner_run "${runner_args[@]}" -- "${xcodebuild_args[@]}" || package_status=$?
  package_wall=$SECONDS
  python3 Scripts/phase-timing.py end compile-and-test "$phase_started" "$package"

  # Record per-package timings for on-demand hotspot mining (test-timing.py).
  # Preserve Xcode failures when timing export fails. Successful suite-filtered
  # runs additionally require complete case evidence, even with timing disabled.
  # Build-for-testing has no executed cases to record.
  local scope_validated=false
  if [[ "$ACTION" == "test" || "$ACTION" == "test-without-building" ]] \
    && [[ -f "$result_bundle/Info.plist" ]] \
    && [[ "${TRINKET_RECORD_TIMING:-1}" != "0" || -n "$TEST_SUITE" ]]; then
    local timing_args=(--mode "package:$package" --run "$invocation_id" \
      --wall "$package_wall" --xcresult "$result_bundle")
    if [[ -n "${XCODE_RUNNER_MANIFEST_PATH:-}" ]]; then timing_args+=(--manifest "$XCODE_RUNNER_MANIFEST_PATH"); fi
    if [[ "$ACTION" == "test-without-building" ]]; then timing_args+=(--no-build); fi
    if [[ -n "$TEST_SUITE" ]]; then timing_args+=("--$SUITE_FILTER_MODE" "$TEST_SUITE"); fi
    if python3 ./Scripts/test-timing.py record "${timing_args[@]}"; then
      scope_validated=true
    else
      echo "Warning: failed to record or validate timing for package:$package" >&2
    fi
  fi
  if [[ -n "$TEST_SUITE" && "$scope_validated" != true && "$package_status" -eq 0 ]]; then
    echo "Cannot prove the requested package suite filter; refusing a false-green result." >&2
    package_status=1
    xcode_runner_write_manifest "$result_bundle" "$package_report_prefix" "$package_status" "$package"
  fi

  if [[ "$package_status" -ne 0 ]]; then
    return "$package_status"
  fi

  if [[ "$ACTION" == "test" || "$ACTION" == "build-for-testing" ]]; then
    touch_build_stamp "$RESULTS_DIR" "package_$package" || return $?
  fi
  return 0
}

if [[ ${#PACKAGES[@]} -eq 1 ]]; then
  run_one_package "${PACKAGES[0]}" false
  exit $?
fi

# Multi-package: parallelize across per-package DerivedData tenants.
cpu_count="$(sysctl -n hw.ncpu 2>/dev/null || nproc 2>/dev/null || echo 4)"
jobs="$cpu_count"
if [[ "$jobs" -gt ${#PACKAGES[@]} ]]; then
  jobs=${#PACKAGES[@]}
fi
if [[ "$jobs" -lt 1 ]]; then
  jobs=1
fi
# Builds use generic destinations and isolated DerivedData. Tests share one
# booted simulator; concurrent xcodebuild test runs SIGKILL / empty-destination
# on GitHub-hosted runners.
if [[ "$ACTION" == "test" || "$ACTION" == "test-without-building" ]]; then
  if [[ "${CI:-}" == "true" || "${GITHUB_ACTIONS:-}" == "true" ]]; then
    jobs=1
  elif [[ -n "${TRINKET_PACKAGE_TEST_JOBS:-}" ]]; then
    jobs="${TRINKET_PACKAGE_TEST_JOBS}"
    [[ "$jobs" =~ ^[0-9]+$ ]] || jobs=1
    (( jobs >= 1 )) || jobs=1
    if [[ "$jobs" -gt ${#PACKAGES[@]} ]]; then jobs=${#PACKAGES[@]}; fi
  fi
fi

if [[ "$ACTION" != "test-without-building" ]]; then
  phase_started="$(python3 Scripts/phase-timing.py begin)"
  begin_build_stamps "$RESULTS_DIR" package_batch
  TRINKET_BATCH_IDENTITY="${TRINKET_BUILD_STARTED_IDENTITY:-}"
  TRINKET_BATCH_INPUT_SNAPSHOT="${TRINKET_BUILD_STARTED_INPUT_SNAPSHOT:-}"
  TRINKET_BATCH_PARENT_PID="${BASHPID:-$$}"
  TRINKET_BATCH_PARENT_START="$(ps -o lstart= -p "$TRINKET_BATCH_PARENT_PID")"
  TRINKET_BATCH_PREPARED_ROOT="$DERIVED_DATA_PATH"
  export TRINKET_BATCH_IDENTITY TRINKET_BATCH_INPUT_SNAPSHOT TRINKET_BATCH_PARENT_PID TRINKET_BATCH_PARENT_START TRINKET_BATCH_PREPARED_ROOT
  python3 Scripts/phase-timing.py end shared-input-preparation "$phase_started" package-runner
fi

package_run_token="$(date -u +%Y%m%dT%H%M%SZ)-$$-${RANDOM:-0}"
package_output_root="$RESULTS_DIR/.deferred/test-package-$package_run_token"
mkdir -p "$package_output_root"

if [[ "$ACTION" == "build-for-testing" ]]; then
  echo "Building ${#PACKAGES[@]} package schemes for testing in parallel (jobs=$jobs)..."
else
  echo "Running ${#PACKAGES[@]} package test schemes in parallel (jobs=$jobs)..."
fi

worker_args=(--defer-terminal-output)
case "$ACTION" in
  test-without-building) worker_args=(--no-build "${worker_args[@]}") ;;
  build-for-testing) worker_args=(--build-for-testing "${worker_args[@]}") ;;
esac
if [[ -n "$DESTINATION" ]]; then worker_args+=(--destination "$DESTINATION"); fi
if [[ "$QUIET" == "true" ]]; then worker_args+=(--quiet); fi
if [[ "$VERBOSE" == "true" ]]; then worker_args+=(--verbose); fi
if [[ -n "$REPORT_PREFIX" ]]; then worker_args+=(--report-prefix "$REPORT_PREFIX"); fi
if [[ "$INCLUDE_BALANCE_SWEEP_TESTS" == "true" ]]; then worker_args+=(--include-balance-sweep-tests); fi
if [[ -n "$ITERATIONS" ]]; then worker_args+=(--iterations "$ITERATIONS"); fi
if [[ "$RUN_UNTIL_FAILURE" == "true" ]]; then worker_args+=(--run-tests-until-failure); fi

failed=0
# Children share the prepared generation stamp and write per-package evidence.
printf '%s\n' "${PACKAGES[@]}" | env DERIVED_DATA_PATH="$DERIVED_DATA_PATH" RESULTS_DIR="$RESULTS_DIR" \
  TRINKET_PACKAGE_OUTPUT_ROOT="$package_output_root" SKIP_GENERATE=1 \
  xargs -P "$jobs" -I{} bash -c '
  set -euo pipefail
  package="$1"
  shift
  status=0
  ./Scripts/test-package.sh "$package" "$@" >"$TRINKET_PACKAGE_OUTPUT_ROOT/$package.stdout" 2>&1 || status=$?
  printf "%s\n" "$status" >"$TRINKET_PACKAGE_OUTPUT_ROOT/$package.status"
  exit "$status"
' _ {} "${worker_args[@]}" || failed=1

# One bounded report for the invocation; verbose mode retains complete worker output.
summary_args=("$package_output_root" "${PACKAGES[@]}")
if [[ "$VERBOSE" == "true" ]]; then summary_args=(--verbose "${summary_args[@]}"); fi
python3 Scripts/package-diagnostics.py "${summary_args[@]}" || failed=1

exit "$failed"
