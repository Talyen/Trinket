#!/usr/bin/env bash
# Routine verified runs use qualified native logic; qualification/nightly retain iOS.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${1:-}" == --help ]]; then
  echo "Usage: $0 <Package...> (CI native/iOS dispatcher; qualification/nightly retain iOS comparators)"
  exit 0
fi
source Scripts/build-inputs.env
seen=()
for package in "$@"; do
  valid=false
  for known in "${TRINKET_TEST_PACKAGES[@]}"; do [[ "$package" != "$known" ]] || valid=true; done
  if [[ "$valid" != true || " ${seen[*]-} " == *" $package "* ]]; then
    echo "Unknown or duplicate package: $package" >&2; exit 2
  fi
  seen+=("$package")
done
native=()
ios=()
native_logic="${TRINKET_CI_NATIVE_LOGIC:-false}"
if [[ "${GITHUB_EVENT_NAME:-}" == push ]]; then native_logic=true; fi
qualified_native="${TRINKET_CI_NATIVE_PACKAGES-BattleEngine TrinketCore}"
for package in "$@"; do
  if [[ "$native_logic" == true && " $qualified_native " == *" $package "* ]]; then
    native+=("$package")
  else
    ios+=("$package")
  fi
done
if (( $# == 0 )); then echo "Expected package scope." >&2; exit 2; fi
# A pure-logic failure must not suppress the shard's save and app-state evidence.
# Keep the first failure while allowing each selected backend to finish.
status=0
if (( ${#native[@]} )); then
  for package in "${native[@]}"; do
    native_status=0
    ./Scripts/test-package-host.sh "$package" || native_status=$?
    if (( status == 0 )); then status=$native_status; fi
  done
fi
if (( ${#ios[@]} )) && [[ "${GITHUB_ACTIONS:-}" == true && "${TRINKET_CI_SIMULATOR_AVAILABLE:-}" == false ]]; then
  python3 Scripts/ci-test-capability.py --scope "ios-packages:${ios[*]}" --unavailable 'No compatible installed iOS simulator was prepared.'
  exit "$status"
fi
# Compile for a generic destination before booting a simulator. Limit peak
# memory by preparing one package at a time on disposable GitHub Macs.
test_args=()
if [[ "${GITHUB_ACTIONS:-}" == true && "${RUNNER_ENVIRONMENT:-}" == github-hosted &&
      "${TRINKET_CI_DISPOSABLE_GUESTS:-}" == 1 ]] && (( ${#ios[@]} )); then
  for package in "${ios[@]}"; do
    ./Scripts/test-package.sh --build-for-testing "$package" || exit $?
  done
  test_args=(--no-build)
fi
# Purchase cancellation contracts have a deliberate one-minute limit. Run them
# separately from heavy MainActor save/career tests, retaining both disjoint sets.
regular_ios=()
state=false
if (( ${#ios[@]} )); then
  for package in "${ios[@]}"; do
    if [[ "$package" == TrinketAppState ]]; then state=true; else regular_ios+=("$package"); fi
  done
fi
if [[ "$state" == true ]]; then
  ios_status=0
  ./Scripts/test-package.sh ${test_args[@]+"${test_args[@]}"} --only-suite FullGameStoreTests TrinketAppState || ios_status=$?
  if (( status == 0 )); then status=$ios_status; fi
fi
if (( ${#regular_ios[@]} )); then
  ios_status=0
  ./Scripts/test-package.sh ${test_args[@]+"${test_args[@]}"} "${regular_ios[@]}" || ios_status=$?
  if (( status == 0 )); then status=$ios_status; fi
fi
if [[ "$state" == true ]]; then
  ios_status=0
  ./Scripts/test-package.sh ${test_args[@]+"${test_args[@]}"} --skip-suite FullGameStoreTests TrinketAppState || ios_status=$?
  if (( status == 0 )); then status=$ios_status; fi
fi
exit "$status"
